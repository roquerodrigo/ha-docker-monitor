import pytest

INCOMPLETE = {
    "sensor.prometheus_cpu": "online_cpus",
    "sensor.prometheus_memory": "memory_limit_mb",
    "sensor.prometheus_uptime": None,
    "sensor.prometheus_image": None,
    "sensor.prometheus_image_tag": None,
}


@pytest.mark.parametrize(
    ("entity_id", "value"),
    [
        ("sensor.prometheus_cpu", "40.0"),
        ("sensor.prometheus_memory", "90.0"),
        ("sensor.prometheus_uptime", "2026-11-10T17:30:18+00:00"),
        ("sensor.prometheus_image", "prom/prometheus"),
        ("sensor.prometheus_image_tag", "v2.53.0"),
        ("sensor.nginx_image", "nginx"),
        ("sensor.nginx_image_tag", "1.27"),
    ],
)
async def test_state(hass, loaded_entry, entity_id, value):
    assert hass.states.get(entity_id).state == value


@pytest.mark.parametrize(("entity_id", "attribute"), INCOMPLETE.items())
async def test_what_docker_leaves_out_is_unknown(
    hass, poll, daemon, entity_id, attribute
):
    daemon.answer("/prometheus/json", {"Id": "1" * 64})
    daemon.answer(f"/{'1' * 64}/json", {"Id": "1" * 64})
    daemon.answer("/stats", {})
    await poll()
    state = hass.states.get(entity_id)
    assert state.state == "unknown"
    assert attribute not in state.attributes


async def test_a_new_container_gets_its_sensors(hass, poll, daemon):
    assert len(hass.states.async_entity_ids("sensor")) == 10
    daemon.run("grafana")
    await poll()
    assert len(hass.states.async_entity_ids("sensor")) == 15
    assert hass.states.get("sensor.grafana_cpu").state == "40.0"
