"""Coordinator that polls the running containers of a Docker host."""

import asyncio
from typing import TYPE_CHECKING

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ..api import DockerMonitorApiClientError
from ..const import DOMAIN, LOGGER, RUNNING_STATE
from ..devices import DockerMonitorStaleDeviceRemover, async_update_device_images

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import timedelta

    from homeassistant.core import HomeAssistant

    from ..api import DockerMonitorApiClient
    from ..models import DockerMonitorConfigEntry, DockerMonitorContainer


class DockerMonitorContainersCoordinator(
    DataUpdateCoordinator["Mapping[str, DockerMonitorContainer]"],
):
    """
    Poll the running containers of a Docker host, by container name.

    The first refresh skips the resource use, so the entry sets up without
    waiting for the second Docker takes to sample it. Every later refresh
    includes it, starting with the one the setup leaves in the background.

    A container whose data cannot be fetched is left out of that refresh, so
    only its own entities become unavailable. The refresh fails as a whole only
    when the container list or every container fails.
    """

    config_entry: DockerMonitorConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: DockerMonitorConfigEntry,
        client: DockerMonitorApiClient,
        scan_interval: timedelta,
    ) -> None:
        """Initialize the coordinator with the polling interval of the entry."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=scan_interval,
            always_update=False,
        )
        self._client = client
        self._stale_device_remover = DockerMonitorStaleDeviceRemover(hass, config_entry)
        self._includes_stats = False
        self._unavailable_containers: frozenset[str] = frozenset()

    async def _async_update_data(self) -> Mapping[str, DockerMonitorContainer]:
        """Fetch every running container somebody named."""
        include_stats = self._includes_stats
        self._includes_stats = True
        try:
            states = await self._client.async_list_container_states()
        except DockerMonitorApiClientError as exception:
            self._stale_device_remover.restart_grace_period()
            raise _update_failed(exception) from exception
        self._stale_device_remover.async_remove_missing(states)

        outcomes = await asyncio.gather(
            *(
                self._async_fetch_container(name, include_stats=include_stats)
                for name, state in states.items()
                if state == RUNNING_STATE
            ),
        )
        containers = {
            name: outcome
            for name, outcome in outcomes
            if not isinstance(outcome, DockerMonitorApiClientError)
        }
        failures = {
            name: outcome
            for name, outcome in outcomes
            if isinstance(outcome, DockerMonitorApiClientError)
        }
        if failures and not containers:
            first_failure = next(iter(failures.values()))
            raise _update_failed(first_failure) from first_failure

        self._log_availability_changes(containers, failures)
        async_update_device_images(self.hass, self.config_entry, containers)
        return containers

    async def _async_fetch_container(
        self, name: str, *, include_stats: bool
    ) -> tuple[str, DockerMonitorContainer | DockerMonitorApiClientError]:
        """Fetch one container, returning the error instead of raising it."""
        try:
            return name, await self._client.async_get_container(
                name, include_stats=include_stats
            )
        except DockerMonitorApiClientError as exception:
            return name, exception

    def _log_availability_changes(
        self,
        containers: Mapping[str, DockerMonitorContainer],
        failures: Mapping[str, DockerMonitorApiClientError],
    ) -> None:
        """Log once when a container stops answering and once when it is back."""
        for name, failure in failures.items():
            if name not in self._unavailable_containers:
                LOGGER.info("Container %s is unavailable: %s", name, failure)
        for name in containers:
            if name in self._unavailable_containers:
                LOGGER.info("Container %s is available again", name)
        self._unavailable_containers = frozenset(failures)


def _update_failed(exception: DockerMonitorApiClientError) -> UpdateFailed:
    return UpdateFailed(
        translation_domain=DOMAIN,
        translation_key="update_failed",
        translation_placeholders={"error": str(exception)},
    )
