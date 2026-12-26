from datetime import timedelta

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry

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
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert daemon.open_clients == []


async def test_an_entry_of_a_later_version_is_refused(hass, network):
    entry = MockConfigEntry(domain=DOMAIN, version=3)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR
