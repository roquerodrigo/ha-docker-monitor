"""Entries whose address was changed while their unique id was not."""

from homeassistant.config_entries import ConfigEntryState
from pytest_homeassistant.common import MockConfigEntry

from custom_components.docker_monitor.const import DOMAIN
from tests.conftest import OTHER_URL, SOCKET_URL


def _entry(hass, url: str, unique_id: str) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"docker_host": url},
        unique_id=unique_id,
        version=2,
        minor_version=1,
    )
    entry.add_to_hass(hass)
    return entry


async def test_the_unique_id_follows_the_address(hass, network):
    entry = _entry(hass, OTHER_URL, "unix_var_run_docker_sock")
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.unique_id == "tcp_192_0_2_10_2375"
    assert (entry.version, entry.minor_version) == (2, 2)
    assert entry.data == {"docker_host": OTHER_URL}


async def test_two_entries_of_the_same_host_keep_working(hass, network):
    changed = _entry(hass, OTHER_URL, "unix_var_run_docker_sock")
    added = _entry(hass, OTHER_URL, "tcp_192_0_2_10_2375")
    assert await hass.config_entries.async_setup(changed.entry_id)
    await hass.async_block_till_done()
    assert (changed.state, added.state) == (ConfigEntryState.LOADED,) * 2
    assert changed.unique_id is None
    assert added.unique_id == "tcp_192_0_2_10_2375"


async def test_an_entry_that_is_right_stays_as_it_is(hass, network):
    entry = _entry(hass, SOCKET_URL, "unix_var_run_docker_sock")
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.unique_id == "unix_var_run_docker_sock"


async def test_two_entries_with_swapped_addresses_get_their_own_ids(hass, network):
    first = _entry(hass, OTHER_URL, "unix_var_run_docker_sock")
    second = _entry(hass, SOCKET_URL, "tcp_192_0_2_10_2375")
    assert await hass.config_entries.async_setup(first.entry_id)
    await hass.async_block_till_done()
    assert (first.state, second.state) == (ConfigEntryState.LOADED,) * 2
    assert first.unique_id == "tcp_192_0_2_10_2375"
    assert second.unique_id == "unix_var_run_docker_sock"
