"""Container a device stands for."""

from typing import TYPE_CHECKING

from ..const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import AnyDeviceEntry


def container_name_of(device: AnyDeviceEntry) -> str | None:
    """Return the container name a device is keyed by."""
    for domain, identifier in device.identifiers:
        if domain == DOMAIN:
            return identifier
    return None
