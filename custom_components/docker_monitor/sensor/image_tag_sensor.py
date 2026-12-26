"""Image tag sensor of a container."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..entities import DockerMonitorContainerEntity


class DockerMonitorImageTagSensor(DockerMonitorContainerEntity, SensorEntity):
    """Tag of the image a container runs."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:tag-outline"
    _attr_translation_key = "image_tag"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry and the container name."""
        return (
            f"{self.coordinator.config_entry.entry_id}_{self._container_name}_image_tag"
        )

    @property
    def native_value(self) -> str | None:
        """Return the tag, or ``None`` when only a digest or an id names the image."""
        container = self._container
        return container.image.tag if container and container.image else None
