"""Memory usage sensor of a container."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfInformation

from ..entities import DockerMonitorContainerEntity


class DockerMonitorMemorySensor(DockerMonitorContainerEntity, SensorEntity):
    """Memory a container uses, without the page cache."""

    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_icon = "mdi:memory"
    _attr_native_unit_of_measurement = UnitOfInformation.MEGABYTES
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    _attr_translation_key = "memory"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry and the container name."""
        return f"{self.coordinator.config_entry.entry_id}_{self._container_name}_memory"

    @property
    def native_value(self) -> float | None:
        """Return the memory in use."""
        container = self._container
        return container.memory_usage_mb if container else None

    @property
    def extra_state_attributes(self) -> dict[str, float] | None:
        """Return the memory limit of the container."""
        container = self._container
        if container is None or container.memory_limit_mb is None:
            return None
        return {"memory_limit_mb": container.memory_limit_mb}
