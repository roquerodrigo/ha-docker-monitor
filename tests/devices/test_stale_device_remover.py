from datetime import timedelta
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry

from custom_components.docker_monitor.const import DOMAIN, STALE_DEVICE_GRACE_PERIOD
from custom_components.docker_monitor.devices import (
    DockerMonitorStaleDeviceRemover,
)

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory


def _entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"docker_host": "unix:///var/run/docker.sock"},
        version=2,
    )
    entry.add_to_hass(hass)
    return entry


def _device(hass, entry: MockConfigEntry, container_name: str) -> dr.DeviceEntry:
    return dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, container_name)},
        name=container_name,
    )


def _device_exists(hass, device: dr.DeviceEntry) -> bool:
    return dr.async_get(hass).async_get(device.id) is not None


async def test_keeps_device_of_existing_container(hass):
    entry = _entry(hass)
    device = _device(hass, entry, "prometheus")
    remover = DockerMonitorStaleDeviceRemover(hass, entry, STALE_DEVICE_GRACE_PERIOD)

    remover.async_remove_missing({"prometheus": "exited"})

    assert _device_exists(hass, device)


async def test_keeps_missing_container_within_grace_period(
    hass,
    freezer: FrozenDateTimeFactory,
):
    entry = _entry(hass)
    device = _device(hass, entry, "grafana")
    remover = DockerMonitorStaleDeviceRemover(hass, entry, STALE_DEVICE_GRACE_PERIOD)

    remover.async_remove_missing({})
    freezer.tick(STALE_DEVICE_GRACE_PERIOD - timedelta(seconds=1))
    remover.async_remove_missing({})

    assert _device_exists(hass, device)


async def test_removes_container_missing_past_grace_period(
    hass,
    freezer: FrozenDateTimeFactory,
):
    entry = _entry(hass)
    device = _device(hass, entry, "grafana")
    remover = DockerMonitorStaleDeviceRemover(hass, entry, STALE_DEVICE_GRACE_PERIOD)

    remover.async_remove_missing({})
    freezer.tick(STALE_DEVICE_GRACE_PERIOD)
    remover.async_remove_missing({})

    assert not _device_exists(hass, device)


async def test_removes_device_through_registry_removal(
    hass,
    freezer: FrozenDateTimeFactory,
):
    entry = _entry(hass)
    device = _device(hass, entry, "grafana")
    device_registry = dr.async_get(hass)
    remover = DockerMonitorStaleDeviceRemover(hass, entry, STALE_DEVICE_GRACE_PERIOD)

    remover.async_remove_missing({})
    freezer.tick(STALE_DEVICE_GRACE_PERIOD)
    with (
        patch.object(
            device_registry,
            "async_remove_device",
            wraps=device_registry.async_remove_device,
        ) as remove_device,
        patch.object(
            device_registry,
            "async_update_device",
            wraps=device_registry.async_update_device,
        ) as update_device,
    ):
        remover.async_remove_missing({})

    remove_device.assert_called_once_with(device.id)
    update_device.assert_not_called()


async def test_recreated_container_restarts_grace_period(
    hass,
    freezer: FrozenDateTimeFactory,
):
    entry = _entry(hass)
    device = _device(hass, entry, "grafana")
    remover = DockerMonitorStaleDeviceRemover(hass, entry, STALE_DEVICE_GRACE_PERIOD)

    remover.async_remove_missing({})
    freezer.tick(STALE_DEVICE_GRACE_PERIOD - timedelta(seconds=1))
    remover.async_remove_missing({"grafana": "running"})
    freezer.tick(timedelta(seconds=1))
    remover.async_remove_missing({})

    assert _device_exists(hass, device)


async def test_ignores_device_without_container_identifier(
    hass,
    freezer: FrozenDateTimeFactory,
):
    entry = _entry(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("other_domain", "grafana")},
    )
    remover = DockerMonitorStaleDeviceRemover(hass, entry, STALE_DEVICE_GRACE_PERIOD)

    remover.async_remove_missing({})
    freezer.tick(STALE_DEVICE_GRACE_PERIOD)
    remover.async_remove_missing({})

    assert _device_exists(hass, device)


@pytest.fixture
def device(hass, loaded_entry):
    def _find() -> dr.DeviceEntry | None:
        return dr.async_get(hass).async_get_device_by_identifier(
            (DOMAIN, "prometheus"), loaded_entry.entry_id
        )

    return _find


async def test_the_time_of_an_outage_does_not_count(poll, daemon, device):
    del daemon.containers["prometheus"]
    await poll()
    daemon.fail("/containers/json")
    await poll(STALE_DEVICE_GRACE_PERIOD)
    daemon.failures.clear()
    await poll()
    assert device() is not None


async def test_a_host_that_fails_now_and_then_still_loses_its_stale_devices(
    poll, daemon, device
):
    del daemon.containers["prometheus"]
    await poll()
    for answered in range(1, 21):
        assert device() is not None
        if answered % 5 == 0:
            daemon.fail("/containers/json")
            await poll()
            daemon.failures.clear()
        await poll()
    assert device() is None


def test_the_grace_period():
    assert timedelta(minutes=5) == STALE_DEVICE_GRACE_PERIOD
