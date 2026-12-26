"""Migration of version 1, which stored the path of the Docker socket."""

from typing import TYPE_CHECKING

from ..connection import DockerMonitorDockerHost

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import DockerMonitorConfigEntry


def migrate_socket_path(hass: HomeAssistant, entry: DockerMonitorConfigEntry) -> None:
    """Store the address as a URL, and rename an entry still named after the path."""
    socket_path = str(entry.data["socket_path"])
    docker_host = DockerMonitorDockerHost(socket_path)
    hass.config_entries.async_update_entry(
        entry,
        data={"docker_host": docker_host.url},
        title=docker_host.url if entry.title == socket_path else entry.title,
        unique_id=docker_host.unique_id,
        version=2,
    )
