"""Diagnostics support for docker_monitor."""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.config_entries import ConfigEntryState

from .const import CONF_DEVICE_NAME_SUFFIX, CONF_DOCKER_HOST

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import (
        DockerMonitorConfigEntry,
        DockerMonitorContainer,
        DockerMonitorDiagnosticsPayload,
        JsonObject,
    )

TO_REDACT: frozenset[str] = frozenset({CONF_DEVICE_NAME_SUFFIX, CONF_DOCKER_HOST})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: DockerMonitorConfigEntry,
) -> DockerMonitorDiagnosticsPayload:
    """
    Return diagnostics without the entry title, which is the address of the host.

    They are also asked for when the setup failed, and the runtime data only
    exists on a loaded entry.
    """
    containers = None
    if entry.state is ConfigEntryState.LOADED:
        containers = [
            _describe_container(container)
            for container in entry.runtime_data.coordinator.data.values()
        ]
    return {
        "entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "containers": containers,
    }


def _describe_container(container: DockerMonitorContainer) -> JsonObject:
    """Describe a container without the registry of its image."""
    return asdict(container) | {
        "image": _redact_registry(container.image.reference)
        if container.image
        else None,
        "started_at": container.started_at.isoformat()
        if container.started_at
        else None,
    }


def _redact_registry(reference: str) -> str:
    """
    Hide the registry of an image, which may be a machine of the user.

    Docker reads what comes before the first slash as a registry only when it
    has a dot or a port, or is ``localhost``.
    """
    registry, _, path = reference.partition("/")
    if path and (registry == "localhost" or "." in registry or ":" in registry):
        return f"{REDACTED}/{path}"
    return reference
