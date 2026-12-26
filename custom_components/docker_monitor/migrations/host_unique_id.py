"""Migration of version 2.1, whose unique id could be of an earlier address."""

from typing import TYPE_CHECKING

from ..connection import DockerMonitorDockerHost
from ..const import CONF_DOCKER_HOST, DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import DockerMonitorConfigEntry


def migrate_host_unique_id(
    hass: HomeAssistant, entry: DockerMonitorConfigEntry
) -> None:
    """
    Derive the unique id from the address the entry holds now.

    When another entry already has it, this one goes without, so that both keep
    working and the address it had before can be added again.
    """
    unique_id = DockerMonitorDockerHost(entry.data[CONF_DOCKER_HOST]).unique_id
    owner = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, unique_id)
    hass.config_entries.async_update_entry(
        entry,
        unique_id=unique_id if owner in (None, entry) else None,
        minor_version=2,
    )
