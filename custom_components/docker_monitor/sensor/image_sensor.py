"""Image sensor of a container."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..entities import DockerMonitorContainerEntity


class DockerMonitorImageSensor(DockerMonitorContainerEntity, SensorEntity):
    """Image a container runs, without the tag."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:docker"
    _attr_translation_key = "image"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry and the container name."""
        return f"{self.coordinator.config_entry.entry_id}_{self._container_name}_image"

    @property
    def native_value(self) -> str | None:
        """Return the repository of the image."""
        container = self._container
        return container.image.repository if container and container.image else None
