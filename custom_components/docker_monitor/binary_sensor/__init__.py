"""Binary sensor platform for docker_monitor."""

from typing import TYPE_CHECKING

from homeassistant.core import callback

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
    known_containers: set[str] = set()

    @callback
    def _async_add_new_entities() -> None:
        checked_names = {
            name
            for name, container in coordinator.data.items()
            if container.health_status is not None
        }
        new_names = checked_names - known_containers
        known_containers.update(new_names)
        async_add_entities(
            DockerMonitorHealthBinarySensor(coordinator, name)
            for name in sorted(new_names)
        )

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))
