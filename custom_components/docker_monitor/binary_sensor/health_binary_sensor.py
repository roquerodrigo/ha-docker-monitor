"""Health check binary sensor of a container."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory

from ..entities import DockerMonitorContainerEntity

_HEALTHY = "healthy"


class DockerMonitorHealthBinarySensor(DockerMonitorContainerEntity, BinarySensorEntity):
    """Whether the health check of a container reports a problem."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:heart-pulse"
    _attr_translation_key = "health"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry and the container name."""
        return f"{self.coordinator.config_entry.entry_id}_{self._container_name}_health"

    @property
    def is_on(self) -> bool | None:
        """Return whether the container is anything but healthy."""
        container = self._container
        if container is None or container.health_status is None:
            return None
        return container.health_status != _HEALTHY
