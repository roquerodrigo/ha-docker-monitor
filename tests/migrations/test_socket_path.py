import pytest
from homeassistant.config_entries import ConfigEntryState
from pytest_homeassistant.common import MockConfigEntry

from custom_components.docker_monitor.const import DOMAIN
from tests.conftest import SOCKET_URL


@pytest.mark.parametrize(
    ("title", "migrated_title"),
    [("/var/run/docker.sock", SOCKET_URL), ("Home server", "Home server")],
)
async def test_the_path_becomes_a_url_and_a_chosen_title_stays(
    hass, network, title, migrated_title
):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={"socket_path": "/var/run/docker.sock"},
        unique_id="var_run_docker_sock",
        version=1,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 2
    assert entry.data == {"docker_host": SOCKET_URL}
    assert entry.title == migrated_title
    assert entry.unique_id == "unix_var_run_docker_sock"
