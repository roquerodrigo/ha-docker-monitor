import pytest

from custom_components.docker_monitor.api import (
    DockerMonitorApiClient,
    DockerMonitorApiClientCommunicationError,
)
from tests.conftest import SOCKET_URL


@pytest.fixture
async def client(network):
    client = DockerMonitorApiClient(SOCKET_URL)
    await client.async_connect()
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


async def test_skipping_the_stats_leaves_their_request_out(client, daemon):
    container = await client.async_get_container("prometheus", include_stats=False)
    assert container.health_status == "healthy"
    assert container.cpu_percent is None
    assert container.memory_usage_mb is None
    assert not [path for path in daemon.requests if path.endswith("/stats")]


async def test_a_container_that_is_gone(client):
    with pytest.raises(DockerMonitorApiClientCommunicationError):
        await client.async_get_container("removed")
