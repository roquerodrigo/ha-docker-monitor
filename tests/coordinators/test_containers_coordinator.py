import asyncio
from datetime import timedelta

import pytest
from homeassistant.const import STATE_UNAVAILABLE

from custom_components.docker_monitor.api import DockerMonitorApiClient
from custom_components.docker_monitor.const import DOMAIN
from custom_components.docker_monitor.coordinators import (
    DockerMonitorContainersCoordinator,
)
from tests.conftest import SOCKET_URL


def _state(hass, entity_id: str) -> str:
    return hass.states.get(entity_id).state


@pytest.fixture
async def coordinator(
    hass, config_entry, network
) -> DockerMonitorContainersCoordinator:
    """Coordinator built outside of a setup, where nothing fills in the entry."""
    return DockerMonitorContainersCoordinator(
        hass=hass,
        config_entry=config_entry,
        client=DockerMonitorApiClient(SOCKET_URL),
        scan_interval=timedelta(seconds=42),
    )


def test_what_the_coordinator_is_built_with(coordinator, config_entry):
    assert coordinator.name == DOMAIN
    assert coordinator.config_entry is config_entry
    assert coordinator.update_interval == timedelta(seconds=42)
    assert coordinator.always_update is False


async def test_only_running_containers_are_fetched(poll, daemon, loaded_entry):
    daemon.stop("nginx")
    daemon.requests.clear()
    await poll()
    assert set(loaded_entry.runtime_data.coordinator.data) == {"prometheus"}
    assert not [path for path in daemon.requests if "/nginx/" in path]


async def test_the_first_refresh_leaves_the_stats_to_the_next_one(
    hass, config_entry, network, daemon
):
    daemon.frozen.add("/stats")
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert _state(hass, "sensor.prometheus_image_tag") == "v2.53.0"
    assert _state(hass, "sensor.prometheus_cpu") == "unknown"

    daemon.frozen.clear()
    await config_entry.runtime_data.coordinator.async_refresh()
    assert _state(hass, "sensor.prometheus_cpu") == "40.0"


async def test_a_container_that_fails_leaves_the_others_alone(hass, poll, daemon):
    daemon.fail("/nginx/json")
    await poll()
    assert _state(hass, "sensor.nginx_cpu") == STATE_UNAVAILABLE
    assert _state(hass, "sensor.prometheus_cpu") == "40.0"

    daemon.failures.clear()
    await poll()
    assert _state(hass, "sensor.nginx_cpu") == "40.0"


async def test_an_unavailable_container_is_logged_once_per_change(poll, daemon, caplog):
    daemon.fail("/nginx/json")
    await poll()
    await poll()
    daemon.failures.clear()
    await poll()
    await poll()
    messages = [
        record.getMessage()
        for record in caplog.records
        if record.getMessage().startswith("Container nginx is")
    ]
    assert len(messages) == 2
    assert messages[0].startswith("Container nginx is unavailable: ")
    assert messages[1] == "Container nginx is available again"


@pytest.mark.parametrize("ending", ["/containers/json", "x/json"])
async def test_an_outage_ends_on_the_next_successful_poll(
    hass, poll, daemon, loaded_entry, ending
):
    if ending == "x/json":
        daemon.stop("prometheus")
    daemon.fail(ending)
    await poll()
    assert not loaded_entry.runtime_data.coordinator.last_update_success
    assert _state(hass, "sensor.nginx_cpu") == STATE_UNAVAILABLE

    daemon.failures.clear()
    await poll()
    assert _state(hass, "sensor.nginx_cpu") == "40.0"


async def test_a_host_without_running_containers_is_not_a_failure(
    poll, daemon, loaded_entry
):
    daemon.stop("prometheus")
    daemon.stop("nginx")
    await poll()
    assert loaded_entry.runtime_data.coordinator.last_update_success
    assert loaded_entry.runtime_data.coordinator.data == {}


async def test_the_containers_are_fetched_at_the_same_time(daemon, loaded_entry):
    everyone_is_here = asyncio.Barrier(2)
    stats = daemon.stats

    async def answer_together(request):
        await everyone_is_here.wait()
        return await stats(request)

    daemon.failures["/stats"] = lambda: answer_together
    coordinator = loaded_entry.runtime_data.coordinator
    async with asyncio.timeout(5):
        await coordinator.async_refresh()
    assert [container.cpu_percent for container in coordinator.data.values()] == [
        40.0,
        40.0,
    ]
