from homeassistant.helpers import device_registry as dr

from custom_components.docker_monitor.const import DOMAIN


async def test_a_container_recreated_with_a_new_image_updates_its_device(
    hass, poll, daemon, loaded_entry
):
    daemon.run("nginx", image="docker.io/library/nginx:1.28")
    await poll()
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, "nginx"), loaded_entry.entry_id
    )
    assert device.sw_version == "docker.io/library/nginx:1.28"
    assert device.manufacturer == "docker.io/library/nginx"
