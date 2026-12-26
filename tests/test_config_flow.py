from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.docker_monitor.api import client
from custom_components.docker_monitor.const import DOMAIN
from tests.conftest import OTHER_URL, SOCKET_URL

INVALID_HOSTS = [
    "ssh://user@192.168.1.10",
    "docker.local",
    "tcp://docker.example:abc",
    "tcp://docker.example:99999",
    "tcp://[::1",
]


async def _add(hass, docker_host: str) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return await _submit(hass, result, docker_host)


async def _reconfigure(hass, entry, docker_host: str) -> dict:
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    return await _submit(hass, result, docker_host)


async def _submit(hass, result, docker_host: str) -> dict:
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={"docker_host": docker_host}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    return result


@pytest.mark.parametrize(
    ("docker_host", "url", "unique_id"),
    [
        ("/var/run/docker.sock", SOCKET_URL, "unix_var_run_docker_sock"),
        (f" {OTHER_URL} ", OTHER_URL, "tcp_192_0_2_10_2375"),
    ],
)
async def test_a_host_is_added_under_its_address(
    hass, network, docker_host, url, unique_id
):
    result = await _add(hass, docker_host)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == url
    assert result["data"] == {"docker_host": url}
    assert result["result"].unique_id == unique_id


async def test_the_same_host_in_another_spelling_is_refused(
    hass, network, config_entry
):
    result = await _add(hass, "/var/run/docker.sock")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize("unique_id", ["unix_run_docker_sock", None])
async def test_the_host_of_an_entry_with_another_id_is_refused(
    hass, network, config_entry, unique_id
):
    """An entry that was disabled during the migration keeps an outdated id."""
    hass.config_entries.async_update_entry(config_entry, unique_id=unique_id)
    result = await _add(hass, SOCKET_URL)
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("break_docker", "error"),
    [
        (lambda daemon: daemon.fail("/containers/json", status=403), "refused"),
        (lambda daemon: daemon.answer("/containers/json", [1]), "unknown"),
        (lambda daemon: daemon.frozen.add("/containers/json"), "connection"),
    ],
)
@pytest.mark.usefixtures("network")
async def test_a_host_that_fails_can_be_tried_again(
    hass, daemon, monkeypatch, break_docker, error
):
    monkeypatch.setattr(client, "REQUEST_TIMEOUT", timedelta(seconds=0.1))
    break_docker(daemon)
    result = await _add(hass, SOCKET_URL)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}
    [field] = result["data_schema"].schema
    assert field.default() == SOCKET_URL
    assert daemon.open_clients == []

    daemon.failures.clear()
    daemon.frozen.clear()
    result = await _submit(hass, result, SOCKET_URL)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert len(daemon.open_clients) == 1


@pytest.mark.parametrize("docker_host", INVALID_HOSTS)
async def test_an_unsupported_address_is_refused_before_connecting(
    hass, network, daemon, docker_host
):
    result = await _add(hass, docker_host)
    assert result["errors"] == {"base": "invalid_host"}
    assert daemon.clients == []


@pytest.mark.parametrize("docker_host", INVALID_HOSTS)
async def test_reconfiguring_to_an_unsupported_address_keeps_the_entry(
    hass, network, config_entry, docker_host
):
    result = await _reconfigure(hass, config_entry, docker_host)
    assert result["errors"] == {"base": "invalid_host"}
    assert config_entry.data == {"docker_host": SOCKET_URL}


async def test_reconfiguring_to_another_address(hass, network, config_entry):
    result = await _reconfigure(hass, config_entry, OTHER_URL)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data == {"docker_host": OTHER_URL}
    assert config_entry.unique_id == "tcp_192_0_2_10_2375"


async def test_the_address_left_behind_can_be_added_again_and_the_new_one_cannot(
    hass, network, config_entry
):
    await _reconfigure(hass, config_entry, OTHER_URL)
    assert (await _add(hass, OTHER_URL))["reason"] == "already_configured"
    assert (await _add(hass, SOCKET_URL))["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("docker_host", "unique_id"),
    [(OTHER_URL, None), (f"{OTHER_URL}/", "tcp_192_0_2_10_2375")],
)
async def test_reconfiguring_to_the_address_of_another_entry_is_refused(
    hass, network, config_entry, docker_host, unique_id
):
    MockConfigEntry(
        domain=DOMAIN,
        data={"docker_host": docker_host},
        unique_id=unique_id,
        version=2,
        minor_version=2,
    ).add_to_hass(hass)
    result = await _reconfigure(hass, config_entry, OTHER_URL)
    assert result["reason"] == "already_configured"
    assert config_entry.data == {"docker_host": SOCKET_URL}


async def test_reconfiguring_to_the_same_address_is_accepted(
    hass, network, config_entry
):
    result = await _reconfigure(hass, config_entry, "/var/run/docker.sock")
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data == {"docker_host": SOCKET_URL}


@pytest.mark.parametrize(
    ("title", "new_title"), [(SOCKET_URL, OTHER_URL), ("Home server", "Home server")]
)
async def test_an_entry_named_after_its_address_follows_it(
    hass, network, config_entry, title, new_title
):
    hass.config_entries.async_update_entry(config_entry, title=title)
    await _reconfigure(hass, config_entry, OTHER_URL)
    assert config_entry.title == new_title


async def test_reconfiguring_a_loaded_entry_sets_it_up_once(
    hass, loaded_entry, other_daemon
):
    await _reconfigure(hass, loaded_entry, OTHER_URL)
    assert loaded_entry.state is ConfigEntryState.LOADED
    probe, setup = other_daemon.clients
    assert other_daemon.open_clients == [setup]
    assert probe is not setup
