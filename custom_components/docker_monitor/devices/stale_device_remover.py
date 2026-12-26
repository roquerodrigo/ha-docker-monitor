"""Removal of devices whose container no longer exists in Docker."""

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from ..const import LOGGER, STALE_DEVICE_GRACE_PERIOD
from .container_name import container_name_of

if TYPE_CHECKING:
    from collections.abc import Collection
    from datetime import datetime

    from homeassistant.core import HomeAssistant

    from ..models import DockerMonitorConfigEntry


class DockerMonitorStaleDeviceRemover:
    """
    Remove the device of a container once Docker no longer has it.

    A stopped container still exists, so its device is kept. A missing one is
    only removed after ``STALE_DEVICE_GRACE_PERIOD``: ``docker compose up``
    recreates a container by deleting it first, and a poll landing in that
    window must not drop the device and its entity customisations.

    At most one polling interval counts between two answers: the time a host was
    offline proves nothing about its containers.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DockerMonitorConfigEntry,
        poll_interval: timedelta,
    ) -> None:
        """Initialize with the entry whose devices are watched."""
        self._hass = hass
        self._entry = entry
        self._poll_interval = poll_interval
        self._missing_for: dict[str, timedelta] = {}
        self._last_answer_at: datetime | None = None

    def async_remove_missing(self, existing_container_names: Collection[str]) -> None:
        """Take in an answer, and remove the devices missing for too long."""
        device_registry = dr.async_get(self._hass)
        elapsed = self._measure_elapsed()
        missing_for: dict[str, timedelta] = {}

        for device in dr.async_entries_for_config_entry(
            device_registry,
            self._entry.entry_id,
        ):
            container_name = container_name_of(device)
            if container_name is None or container_name in existing_container_names:
                continue
            missing_for[device.id] = (
                self._missing_for[device.id] + elapsed
                if device.id in self._missing_for
                else timedelta(0)
            )
            if missing_for[device.id] < STALE_DEVICE_GRACE_PERIOD:
                continue
            LOGGER.info("Removing device of deleted container %s", container_name)
            device_registry.async_remove_device(device.id)
            del missing_for[device.id]

        self._missing_for = missing_for

    def _measure_elapsed(self) -> timedelta:
        """Return how much of the time since the previous answer counts."""
        now = dt_util.utcnow()
        previous_answer_at = self._last_answer_at or now
        self._last_answer_at = now
        return min(now - previous_answer_at, self._poll_interval)
