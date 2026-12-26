from custom_components.docker_monitor.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def test_diagnostics_hold_the_containers(hass, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["entry"]["domain"] == "docker_monitor"
    assert [container["name"] for container in diagnostics["containers"]] == [
        "prometheus",
        "nginx",
    ]
