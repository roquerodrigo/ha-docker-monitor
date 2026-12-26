import asyncio
import errno
import os
import traceback
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest
from aiohttp import web

from custom_components.docker_monitor.api import (
    DockerMonitorApiClient,
    DockerMonitorApiClientCommunicationError,
    DockerMonitorApiClientError,
    DockerMonitorApiClientResponseError,
)
from custom_components.docker_monitor.api import client as client_module
from custom_components.docker_monitor.const import REQUEST_TIMEOUT
from tests.conftest import SOCKET_URL


@pytest.fixture
async def client(network):
    client = DockerMonitorApiClient(SOCKET_URL)
    yield client
    await client.async_close()


async def test_the_states_of_every_container(client, daemon):
    daemon.run("backup", state="exited")
    assert await client.async_list_container_states() == {
        "prometheus": "running",
        "nginx": "running",
        "backup": "exited",
    }


async def test_a_container_with_its_resource_use(client):
    container = await client.async_get_container("prometheus")
    assert container.name == "prometheus"
    assert container.health_status == "healthy"
    assert container.cpu_percent == 40.0
    assert container.memory_usage_mb == 90.0


async def test_a_container_is_inspected_only_once(client, daemon):
    await client.async_get_container("prometheus")
    assert sorted(daemon.requests) == [
        "/v1.47/containers/prometheus/json",
        "/v1.47/containers/prometheus/stats",
        "/version",
        "/version",
    ]


async def test_skipping_the_stats_leaves_their_request_out(client, daemon):
    container = await client.async_get_container("prometheus", include_stats=False)
    assert container.health_status == "healthy"
    assert container.cpu_percent is None
    assert container.memory_usage_mb is None
    assert not [path for path in daemon.requests if path.endswith("/stats")]


async def test_a_container_that_is_gone(client):
    with pytest.raises(DockerMonitorApiClientResponseError, match="HTTP 404"):
        await client.async_get_container("removed")


@pytest.mark.parametrize("ending", ["/version", "/containers/json"])
async def test_a_refusal_is_not_an_outage(client, daemon, ending):
    daemon.fail(ending, status=403)
    with pytest.raises(DockerMonitorApiClientResponseError, match="HTTP 403"):
        await client.async_list_container_states()


async def _read_everything(client: DockerMonitorApiClient) -> None:
    await client.async_list_container_states()
    await client.async_get_container("prometheus")


@pytest.mark.parametrize(
    "ending", ["/version", "/containers/json", "/prometheus/json", "/stats"]
)
async def test_every_request_has_a_timeout(client, daemon, monkeypatch, ending):
    monkeypatch.setattr(client_module, "REQUEST_TIMEOUT", timedelta(seconds=0.1))
    client = DockerMonitorApiClient(SOCKET_URL)
    daemon.frozen.add(ending)
    async with asyncio.timeout(5):
        with pytest.raises(
            DockerMonitorApiClientCommunicationError, match="no answer in"
        ):
            await _read_everything(client)
    await client.async_close()


def test_the_timeout():
    assert timedelta(seconds=30) == REQUEST_TIMEOUT


@pytest.mark.parametrize(
    "answer",
    [
        lambda: web.Response(text="<html></html>", content_type="text/html"),
        lambda: web.Response(text="{", content_type="application/json"),
        lambda: web.json_response("text"),
        lambda: web.json_response([1]),
        lambda: web.json_response([{"Names": ["/prometheus"]}]),
    ],
)
async def test_an_unexpected_answer(client, daemon, answer):
    daemon.failures["/containers/json"] = answer
    with pytest.raises(DockerMonitorApiClientError, match="unexpected answer"):
        await client.async_list_container_states()


@pytest.mark.parametrize("ending", ["/prometheus/json", "/stats"])
async def test_a_container_that_is_not_an_object(client, daemon, ending):
    daemon.answer(ending, [1])
    with pytest.raises(DockerMonitorApiClientError, match="unexpected answer"):
        await client.async_get_container("prometheus")


async def test_an_interrupted_answer_is_an_outage(client, daemon):
    async def interrupt(request):
        response = web.StreamResponse(headers={"Content-Length": "1000"})
        response.content_type = "application/json"
        await response.prepare(request)
        await response.write(b"[")
        request.transport.abort()
        return response

    daemon.failures["/containers/json"] = lambda: interrupt
    with pytest.raises(DockerMonitorApiClientCommunicationError):
        await client.async_list_container_states()


async def test_an_outage_is_explained_without_the_address(client, daemon):
    address = daemon.url.removeprefix("tcp://")
    await daemon.async_stop()
    with pytest.raises(DockerMonitorApiClientCommunicationError) as error:
        await client.async_list_container_states()
    assert os.strerror(errno.ECONNREFUSED) in str(error.value)
    text = "".join(traceback.format_exception(error.value))
    assert address not in text
    assert "127.0.0.1" not in text


@pytest.mark.parametrize("error_class", [aiohttp.ClientError, OSError])
async def test_the_message_of_the_library_is_never_quoted(
    client, monkeypatch, error_class
):
    monkeypatch.setattr(
        aiohttp.ClientSession,
        "request",
        AsyncMock(side_effect=error_class("docker.example:2375")),
    )
    with pytest.raises(DockerMonitorApiClientCommunicationError) as error:
        await client.async_list_container_states()
    assert error_class.__name__ in str(error.value)
    assert "docker.example" not in "".join(traceback.format_exception(error.value))


async def test_a_name_that_does_not_resolve(client, daemon, monkeypatch):
    """Name resolution fails with negative numbers, which are not of the system."""
    unresolved = aiohttp.ClientConnectorDNSError(
        MagicMock(ssl=True), OSError(-2, "Name or service not known")
    )
    monkeypatch.setattr(
        aiohttp.ClientSession, "request", AsyncMock(side_effect=unresolved)
    )
    with pytest.raises(
        DockerMonitorApiClientCommunicationError, match="Docker is unreachable"
    ):
        await client.async_list_container_states()


async def test_closing_twice(client, daemon):
    await client.async_close()
    await client.async_close()
    assert daemon.open_clients == []


async def test_an_address_without_a_scheme():
    with pytest.raises(DockerMonitorApiClientError, match="address"):
        DockerMonitorApiClient("docker.local")
