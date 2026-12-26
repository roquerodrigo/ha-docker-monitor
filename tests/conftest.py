from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.docker_monitor.const import DOMAIN
from tests.docker_daemon import DockerDaemon, serve

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Generator

SOCKET_URL = "unix:///var/run/docker.sock"
OTHER_URL = "tcp://192.0.2.10:2375"


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog) -> Generator:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


@pytest.fixture
def daemon() -> DockerDaemon:
    """Docker of the entry, with one container that has a health check."""
    daemon = DockerDaemon()
    daemon.run("prometheus", image="prom/prometheus:v2.53.0", health="healthy")
    daemon.run("nginx", image="nginx:1.27")
    return daemon


@pytest.fixture
def other_daemon() -> DockerDaemon:
    daemon = DockerDaemon()
    daemon.run("traefik", image="traefik:3.2", health="healthy")
    return daemon


@pytest.fixture
async def network(socket_enabled, daemon, other_daemon) -> AsyncGenerator[None]:
    """Both daemons, answering at the addresses the entries hold."""
    async with serve({SOCKET_URL: daemon, OTHER_URL: other_daemon}):
        yield


@pytest.fixture
def config_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=SOCKET_URL,
        data={"docker_host": SOCKET_URL},
        unique_id="unix_var_run_docker_sock",
        version=2,
        minor_version=2,
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def other_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=OTHER_URL,
        data={"docker_host": OTHER_URL},
        unique_id="tcp_192_0_2_10_2375",
        version=2,
        minor_version=2,
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded_entry(hass, config_entry, network) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return config_entry


@pytest.fixture
def poll(hass, freezer, loaded_entry):
    """Refresh the loaded entry after some time."""

    async def _poll(after: timedelta = timedelta(seconds=15)) -> None:
        freezer.tick(after)
        await loaded_entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    return _poll
