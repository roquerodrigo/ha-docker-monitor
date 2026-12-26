import json

from custom_components.docker_monitor.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def test_diagnostics_describe_the_containers(hass, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    prometheus, _ = diagnostics["containers"]
    assert prometheus == {
        "name": "prometheus",
        "container_id": "000000000000",
        "image": "prom/prometheus:v2.53.0",
        "status": "running",
        "health_status": "healthy",
        "started_at": "2026-11-10T17:30:18.347365+00:00",
        "cpu_percent": 40.0,
        "online_cpus": 4,
        "memory_usage_mb": 90.0,
        "memory_limit_mb": 1024.0,
    }


async def test_diagnostics_hold_no_address(hass, config_entry, network, daemon):
    addresses = ["home-server.example", "var/run", "192.0.2.20", "localhost", "NAS"]
    hass.config_entries.async_update_entry(
        config_entry,
        title="home-server.example",
        options={"scan_interval": 60, "device_name_suffix": "NAS"},
    )
    daemon.run("prometheus", image="192.0.2.20:5000/prometheus:v3")
    daemon.run("nginx", image="localhost/nginx")
    daemon.run("grafana", image="home-server.example/team/grafana:11")
    assert await hass.config_entries.async_setup(config_entry.entry_id)

    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    dump = json.dumps(diagnostics)
    assert not [address for address in addresses if address in dump]
    assert [container["image"] for container in diagnostics["containers"]] == [
        "**REDACTED**/prometheus:v3",
        "**REDACTED**/nginx",
        "**REDACTED**/team/grafana:11",
    ]
    assert diagnostics["entry"]["options"]["scan_interval"] == 60


async def test_diagnostics_of_an_entry_that_failed_to_load(
    hass, config_entry, network, daemon
):
    daemon.fail("/version")
    await hass.config_entries.async_setup(config_entry.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["containers"] is None
    assert diagnostics["entry"]["version"] == 2


async def test_diagnostics_of_a_container_docker_says_nothing_about(
    hass, poll, daemon, loaded_entry
):
    daemon.answer("/prometheus/json", {})
    await poll()
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["containers"][0]["image"] is None
    assert diagnostics["containers"][0]["started_at"] is None
