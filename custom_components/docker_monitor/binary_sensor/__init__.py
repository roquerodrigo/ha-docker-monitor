"""Binary sensor platform for docker_monitor."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform
from homeassistant.core import callback

from ..entities import DockerMonitorContainerEntityAdder
from .health_binary_sensor import DockerMonitorHealthBinarySensor

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import DockerMonitorConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: DockerMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up a health sensor for each container that has a health check."""
    coordinator = entry.runtime_data.coordinator
    adder = DockerMonitorContainerEntityAdder(
        coordinator,
        Platform.BINARY_SENSOR,
        (DockerMonitorHealthBinarySensor,),
        async_add_entities,
    )

    @callback
    def _async_add_health_sensors() -> None:
        adder.async_add(
            {
                name
                for name, container in coordinator.data.items()
                if container.health_status is not None
            }
        )

    _async_add_health_sensors()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_health_sensors))
