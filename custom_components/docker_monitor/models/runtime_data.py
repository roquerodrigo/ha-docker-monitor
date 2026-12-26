"""Runtime data stored on the config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..coordinators import DockerMonitorContainersCoordinator


@dataclass(frozen=True, slots=True)
class DockerMonitorData:
    """What a loaded entry of Docker Monitor holds."""

    coordinator: DockerMonitorContainersCoordinator


type DockerMonitorConfigEntry = ConfigEntry[DockerMonitorData]
