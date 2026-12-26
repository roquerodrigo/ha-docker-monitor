"""Docker Monitor integration for Home Assistant."""

from datetime import timedelta
from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_SCAN_INTERVAL, Platform
from homeassistant.exceptions import ConfigEntryError
from homeassistant.loader import async_get_loaded_integration

from .api import DockerMonitorApiClient, DockerMonitorApiClientError
from .card import DockerMonitorCardRegistration
from .const import DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN
from .coordinators import DockerMonitorContainersCoordinator
from .devices import container_name_of
from .migrations import migrate_host_unique_id, migrate_socket_path
from .models import DockerMonitorData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import AnyDeviceEntry

    from .models import (
        DockerMonitorConfigData,
        DockerMonitorConfigEntry,
        DockerMonitorOptionsData,
    )

PLATFORMS: tuple[Platform, ...] = (Platform.BINARY_SENSOR, Platform.SENSOR)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DockerMonitorConfigEntry,
) -> bool:
    """Set up a Docker host from a config entry."""
    integration = async_get_loaded_integration(hass, entry.domain)
    await DockerMonitorCardRegistration(hass, str(integration.version)).async_register()

    config = cast("DockerMonitorConfigData", entry.data)
    options = cast("DockerMonitorOptionsData", entry.options)
    try:
        client = DockerMonitorApiClient(config["docker_host"])
    except DockerMonitorApiClientError as exception:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="invalid_host",
        ) from exception
    entry.async_on_unload(client.async_close)
    coordinator = DockerMonitorContainersCoordinator(
        hass=hass,
        config_entry=entry,
        client=client,
        scan_interval=timedelta(
            seconds=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS),
        ),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = DockerMonitorData(coordinator=coordinator)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(
        hass,
        coordinator.async_refresh(),
        name=f"{DOMAIN} first resource sample",
    )
    return True


async def async_migrate_entry(
    hass: HomeAssistant,
    entry: DockerMonitorConfigEntry,
) -> bool:
    """Bring an entry of an earlier version to the current one."""
    if entry.version == 1:
        migrate_socket_path(hass, entry)
    if entry.minor_version == 1:
        migrate_host_unique_id(hass, entry)
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: DockerMonitorConfigEntry,
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant,
    entry: DockerMonitorConfigEntry,
) -> None:
    """Take the card out of the dashboards when the last entry is removed."""
    if hass.config_entries.async_entries(DOMAIN):
        return
    integration = async_get_loaded_integration(hass, entry.domain)
    await DockerMonitorCardRegistration(hass, str(integration.version)).async_remove()


async def async_remove_config_entry_device(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: DockerMonitorConfigEntry,
    device_entry: AnyDeviceEntry,
) -> bool:
    """
    Allow deleting the device of a container that is not running.

    A running container is refused, since the next refresh would bring its
    device back. While the entry is not loaded, nothing tells which are running.
    """
    if entry.state is not ConfigEntryState.LOADED:
        return True
    return container_name_of(device_entry) not in entry.runtime_data.coordinator.data
