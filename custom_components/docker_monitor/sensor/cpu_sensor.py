"""CPU usage sensor of a container."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE

from ..entities import DockerMonitorContainerEntity


class DockerMonitorCpuSensor(DockerMonitorContainerEntity, SensorEntity):
    """CPU usage of a container, where 100 % is one fully used CPU."""

    _attr_icon = "mdi:cpu-64-bit"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    _attr_translation_key = "cpu"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry and the container name."""
        return f"{self.coordinator.config_entry.entry_id}_{self._container_name}_cpu"

    @property
    def native_value(self) -> float | None:
        """Return the CPU usage."""
        container = self._container
        return container.cpu_percent if container else None

    @property
    def extra_state_attributes(self) -> dict[str, int] | None:
        """Return how many CPUs the container can use."""
        container = self._container
        if container is None or container.online_cpus is None:
            return None
        return {"online_cpus": container.online_cpus}
