"""Sensor platform for docker_monitor."""

from typing import TYPE_CHECKING

from homeassistant.core import callback

from .cpu_sensor import DockerMonitorCpuSensor
from .image_sensor import DockerMonitorImageSensor
from .image_tag_sensor import DockerMonitorImageTagSensor
from .memory_sensor import DockerMonitorMemorySensor
from .uptime_sensor import DockerMonitorUptimeSensor

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import DockerMonitorConfigEntry

PARALLEL_UPDATES = 0

SENSOR_CLASSES = (
    DockerMonitorCpuSensor,
    DockerMonitorMemorySensor,
    DockerMonitorUptimeSensor,
    DockerMonitorImageSensor,
    DockerMonitorImageTagSensor,
)


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: DockerMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of the running containers and of the ones to come."""
    coordinator = entry.runtime_data.coordinator
    known_containers: set[str] = set()

    @callback
    def _async_add_new_entities() -> None:
        new_names = coordinator.data.keys() - known_containers
        known_containers.update(new_names)
        async_add_entities(
            sensor_class(coordinator, name)
            for name in sorted(new_names)
            for sensor_class in SENSOR_CLASSES
        )

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))
