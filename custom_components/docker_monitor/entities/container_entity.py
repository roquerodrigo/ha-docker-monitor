"""Base entity of a container."""

from abc import abstractmethod
from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..const import ATTRIBUTION, CONF_DEVICE_NAME_SUFFIX, DOMAIN
from ..coordinators import DockerMonitorContainersCoordinator

if TYPE_CHECKING:
    from ..models import DockerMonitorContainer


class DockerMonitorContainerEntity(
    CoordinatorEntity[DockerMonitorContainersCoordinator],
):
    """Base entity of a container, which is one device."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: DockerMonitorContainersCoordinator,
        container_name: str,
    ) -> None:
        """Initialize with the name of the container, which outlives a recreation."""
        super().__init__(coordinator)
        self._container_name = container_name

    @property
    @abstractmethod
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry and the container name."""

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device of the container."""
        container = self._container
        image = container.image if container else None
        return DeviceInfo(
            identifiers={(DOMAIN, self._container_name)},
            name=self._device_name,
            manufacturer=image.repository if image else None,
            sw_version=image.reference if image else None,
        )

    @property
    def available(self) -> bool:
        """Return whether the last refresh brought the container."""
        return super().available and self._container is not None

    @property
    def _container(self) -> DockerMonitorContainer | None:
        """Return the container, or ``None`` while it is not running."""
        return self.coordinator.data.get(self._container_name)

    @property
    def _device_name(self) -> str:
        """Return the container name, followed by the suffix of the entry when set."""
        suffix = str(
            self.coordinator.config_entry.options.get(CONF_DEVICE_NAME_SUFFIX, ""),
        ).strip()
        if not suffix:
            return self._container_name
        return f"{self._container_name} @ {suffix}"
