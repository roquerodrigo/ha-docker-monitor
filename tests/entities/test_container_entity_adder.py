"""The entities of a container that leaves and comes back."""

from datetime import timedelta

import pytest
from homeassistant.helpers import device_registry as dr

from custom_components.docker_monitor import async_remove_config_entry_device
from custom_components.docker_monitor.const import DOMAIN, STALE_DEVICE_GRACE_PERIOD

ENTITY_IDS = {
    "binary_sensor.prometheus_health",
    "sensor.prometheus_cpu",
    "sensor.prometheus_image",
    "sensor.prometheus_image_tag",
    "sensor.prometheus_memory",
    "sensor.prometheus_uptime",
}


@pytest.fixture
def entity_ids(hass):
    def _entity_ids() -> set[str]:
        return {
            entity_id
            for entity_id in hass.states.async_entity_ids()
            if ".prometheus_" in entity_id
        }

    return _entity_ids


def _device(hass, entry) -> dr.DeviceEntry | None:
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, "prometheus"), entry.entry_id
    )


async def test_a_container_recreated_after_its_device_was_removed(
    hass, poll, daemon, loaded_entry, entity_ids
):
    container = daemon.containers.pop("prometheus")
    await poll()
    for _ in range(STALE_DEVICE_GRACE_PERIOD // timedelta(seconds=15)):
        await poll()
    assert _device(hass, loaded_entry) is None
    assert entity_ids() == set()

    daemon.containers["prometheus"] = container
    await poll()
    assert _device(hass, loaded_entry) is not None
    assert entity_ids() == ENTITY_IDS
    assert hass.states.get("sensor.prometheus_cpu").state == "40.0"


async def test_a_container_started_after_the_user_deleted_its_device(
    hass, poll, daemon, loaded_entry, entity_ids
):
    daemon.stop("prometheus")
    await poll()
    device = _device(hass, loaded_entry)
    assert await async_remove_config_entry_device(hass, loaded_entry, device)
    dr.async_get(hass).async_remove_device(device.id)
    await hass.async_block_till_done()
    assert entity_ids() == set()

    daemon.start("prometheus")
    await poll()
    assert entity_ids() == ENTITY_IDS


async def test_a_container_that_only_restarted_keeps_its_entities(
    poll, daemon, entity_ids, caplog
):
    daemon.stop("prometheus")
    await poll()
    daemon.start("prometheus")
    await poll(timedelta(minutes=10))
    assert entity_ids() == ENTITY_IDS
    assert "does not generate unique IDs" not in caplog.text
