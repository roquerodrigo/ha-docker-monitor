"""Sensor platform for docker_monitor."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform
from homeassistant.core import callback

from ..entities import DockerMonitorContainerEntityAdder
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
    adder = DockerMonitorContainerEntityAdder(
        coordinator, Platform.SENSOR, SENSOR_CLASSES, async_add_entities
    )

    @callback
    def _async_add_sensors() -> None:
        adder.async_add(coordinator.data.keys())

    _async_add_sensors()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_sensors))
