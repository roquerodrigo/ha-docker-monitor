"""Image shown on the device of each container."""

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr

from .container_name import container_name_of

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.core import HomeAssistant

    from ..models import DockerMonitorConfigEntry, DockerMonitorContainer


def async_update_device_images(
    hass: HomeAssistant,
    entry: DockerMonitorConfigEntry,
    containers: Mapping[str, DockerMonitorContainer],
) -> None:
    """Show the image each container runs now on the device it already has."""
    registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        container = containers.get(container_name_of(device) or "")
        if container is None or container.image is None:
            continue
        registry.async_update_device(
            device.id,
            manufacturer=container.image.repository,
            sw_version=container.image.reference,
        )
