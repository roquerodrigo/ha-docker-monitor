"""Uptime sensor of a container."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..entities import DockerMonitorContainerEntity

if TYPE_CHECKING:
    from datetime import datetime


class DockerMonitorUptimeSensor(DockerMonitorContainerEntity, SensorEntity):
    """Moment a container last started."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:timer-outline"
    _attr_translation_key = "uptime"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry and the container name."""
        return f"{self.coordinator.config_entry.entry_id}_{self._container_name}_uptime"

    @property
    def native_value(self) -> datetime | None:
        """Return when the container last started."""
        container = self._container
        return container.started_at if container else None
