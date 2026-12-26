import asyncio
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.docker_monitor import async_remove_config_entry_device
from custom_components.docker_monitor.const import DOMAIN


async def _can_delete(hass, entry, identifier: tuple[str, str]) -> bool:
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={identifier}
    )
    return await async_remove_config_entry_device(hass, entry, device)


@pytest.mark.parametrize(
    ("identifier", "deletable"),
    [
        ((DOMAIN, "prometheus"), False),
        ((DOMAIN, "removed-container"), True),
        (("other", "prometheus"), True),
    ],
)
async def test_only_the_device_of_a_running_container_is_refused(
    hass, loaded_entry, identifier, deletable
):
    assert await _can_delete(hass, loaded_entry, identifier) is deletable


@pytest.mark.parametrize("state", ["unloaded", "failed"])
async def test_a_device_can_be_deleted_while_the_entry_is_not_loaded(
    hass, loaded_entry, daemon, state
):
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    if state == "failed":
        daemon.fail("/version")
        await hass.config_entries.async_setup(loaded_entry.entry_id)
        assert loaded_entry.state is ConfigEntryState.SETUP_RETRY
    assert await _can_delete(hass, loaded_entry, (DOMAIN, "prometheus"))


@pytest.mark.parametrize(
    ("options", "seconds"),
    [({}, 15), ({"scan_interval": 60}, 60), ({"scan_interval": 30.0}, 30)],
)
async def test_the_entry_polls_on_its_interval(
    hass, config_entry, network, options, seconds
):
    hass.config_entries.async_update_entry(config_entry, options=options)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    coordinator = config_entry.runtime_data.coordinator
    assert coordinator.update_interval == timedelta(seconds=seconds)


async def test_reloading_and_unloading(hass, loaded_entry, daemon):
    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert len(daemon.open_clients) == 1
    coordinator = loaded_entry.runtime_data.coordinator
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert coordinator._listeners == {}
    assert daemon.open_clients == []


async def test_an_entry_of_a_later_version_is_refused(hass, network):
    entry = MockConfigEntry(domain=DOMAIN, version=3)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR


@pytest.mark.parametrize(
    ("break_docker", "problem"),
    [
        (lambda daemon: daemon.fail("/version", status=403), "HTTP 403"),
        (lambda daemon: daemon.answer("/containers/json", [1]), "unexpected answer"),
        (lambda daemon: daemon.fail("/containers/json"), "HTTP 500"),
        (lambda daemon: daemon.fail("/prometheus/json"), "container prometheus"),
    ],
)
@pytest.mark.usefixtures("network")
async def test_a_setup_that_fails_is_explained_and_leaves_nothing_open(
    hass, config_entry, daemon, break_docker, problem
):
    daemon.stop("nginx")
    break_docker(daemon)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert config_entry.error_reason_translation_key == "update_failed"
    assert problem in config_entry.error_reason_translation_placeholders["error"]
    assert problem in config_entry.reason
    assert len(daemon.clients) == 1
    assert daemon.open_clients == []


async def test_an_address_that_can_never_work_is_not_retried(hass, network):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"docker_host": "docker.local"},
        version=2,
        minor_version=2,
    )
    entry.add_to_hass(hass)
    with patch("aiodocker.Docker", side_effect=ValueError("docker.local")):
        await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.error_reason_translation_key == "invalid_host"


async def test_unloading_during_a_refresh_leaves_nothing_behind(
    hass, loaded_entry, daemon, caplog
):
    daemon.frozen.add("/stats")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=1))
    async with asyncio.timeout(5):
        await daemon.waiting.wait()
    caplog.clear()
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert daemon.open_clients == []
    assert not [record for record in caplog.records if record.levelname == "ERROR"]
    requests = len(daemon.requests)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=1))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(daemon.requests) == requests


async def test_a_host_that_does_not_answer_does_not_delay_the_others(
    hass, network, config_entry, other_entry, daemon
):
    daemon.frozen.add("/version")
    loaded = asyncio.Event()

    def _notice() -> None:
        if other_entry.state is ConfigEntryState.LOADED:
            loaded.set()

    other_entry.async_on_state_change(_notice)
    setup = hass.async_create_task(async_setup_component(hass, DOMAIN, {}))
    async with asyncio.timeout(5):
        await loaded.wait()
    assert hass.states.get("sensor.traefik_image").state == "traefik"
    assert config_entry.state is ConfigEntryState.SETUP_IN_PROGRESS

    daemon.thaw()
    assert await setup
    assert config_entry.state is ConfigEntryState.LOADED
