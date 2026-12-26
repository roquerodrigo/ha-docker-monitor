import pytest
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.helpers import device_registry as dr

from custom_components.docker_monitor.const import DOMAIN


def _device(hass, entry, name="prometheus") -> dr.DeviceEntry:
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, name), entry.entry_id
    )


async def test_a_container_is_a_device_with_its_image(hass, loaded_entry):
    device = _device(hass, loaded_entry)
    assert device.name == "prometheus"
    assert device.manufacturer == "prom/prometheus"
    assert device.sw_version == "prom/prometheus:v2.53.0"


async def test_the_registry_port_is_part_of_the_manufacturer(
    hass, config_entry, network, daemon
):
    daemon.run("registry-app", image="localhost:5000/prometheus:v3")
    await hass.config_entries.async_setup(config_entry.entry_id)
    device = _device(hass, config_entry, "registry-app")
    assert device.manufacturer == "localhost:5000/prometheus"


@pytest.mark.parametrize(
    ("suffix", "name"), [(" NAS ", "prometheus @ NAS"), ("  ", "prometheus")]
)
async def test_the_suffix_of_the_entry_names_the_device(
    hass, config_entry, network, suffix, name
):
    hass.config_entries.async_update_entry(
        config_entry, options={"device_name_suffix": suffix}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert _device(hass, config_entry).name == name


async def test_a_stopped_container_is_unavailable_and_comes_back(hass, poll, daemon):
    daemon.stop("prometheus")
    await poll()
    for entity_id in (
        "sensor.prometheus_cpu",
        "sensor.prometheus_image",
        "binary_sensor.prometheus_health",
    ):
        assert hass.states.get(entity_id).state == STATE_UNAVAILABLE
    daemon.start("prometheus")
    await poll()
    assert hass.states.get("sensor.prometheus_cpu").state == "40.0"
