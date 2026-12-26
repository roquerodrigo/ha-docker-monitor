"""Creation of the entities of the containers a refresh brings."""

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er

from ..const import DOMAIN

if TYPE_CHECKING:
    from collections.abc import Set as AbstractSet

    from homeassistant.const import Platform
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..coordinators import DockerMonitorContainersCoordinator
    from .container_entity import DockerMonitorContainerEntity


class DockerMonitorContainerEntityAdder:
    """
    Add the entities of a container when it appears.

    The entities of a stopped container stay, so its return adds nothing. When
    its device was removed in the meantime, by the grace period or by the user,
    the entities went with it: only the entity registry knows, so it is asked
    every time a container returns.
    """

    def __init__(
        self,
        coordinator: DockerMonitorContainersCoordinator,
        platform: Platform,
        entity_classes: tuple[type[DockerMonitorContainerEntity], ...],
        async_add_entities: AddConfigEntryEntitiesCallback,
    ) -> None:
        """Initialize with the entities one platform has for each container."""
        self._coordinator = coordinator
        self._platform = platform
        self._entity_classes = entity_classes
        self._async_add_entities = async_add_entities
        self._registry = er.async_get(coordinator.hass)
        self._present_names: frozenset[str] = frozenset()
        self._added_unique_ids: set[str] = set()

    @callback
    def async_add(self, container_names: AbstractSet[str]) -> None:
        """Add what is missing for the containers of the latest refresh."""
        returned_names = container_names - self._present_names
        self._present_names = frozenset(container_names)
        entities = [
            entity
            for name in sorted(returned_names)
            for entity_class in self._entity_classes
            if not self._exists(entity := entity_class(self._coordinator, name))
        ]
        self._added_unique_ids.update(entity.unique_id for entity in entities)
        self._async_add_entities(entities)

    def _exists(self, entity: DockerMonitorContainerEntity) -> bool:
        """Tell whether this platform added the entity and nobody removed it."""
        return entity.unique_id in self._added_unique_ids and (
            self._registry.async_get_entity_id(self._platform, DOMAIN, entity.unique_id)
            is not None
        )
