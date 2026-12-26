"""Diagnostics support for docker_monitor."""

from dataclasses import asdict
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import DockerMonitorConfigEntry, DockerMonitorDiagnosticsPayload


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: DockerMonitorConfigEntry,
) -> DockerMonitorDiagnosticsPayload:
    """Return diagnostics for a config entry."""
    return {
        "entry": {
            "title": entry.title,
            "version": entry.version,
            "domain": entry.domain,
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "containers": [
            asdict(container)
            for container in entry.runtime_data.coordinator.data.values()
        ],
    }
