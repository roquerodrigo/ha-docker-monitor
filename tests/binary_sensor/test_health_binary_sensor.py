import pytest


@pytest.mark.parametrize(
    ("health", "value"), [("healthy", "off"), ("unhealthy", "on"), ("starting", "on")]
)
async def test_anything_but_healthy_is_a_problem(hass, poll, daemon, health, value):
    daemon.run("prometheus", health=health)
    await poll()
    assert hass.states.get("binary_sensor.prometheus_health").state == value


async def test_only_containers_with_a_health_check_have_the_sensor(hass, loaded_entry):
    assert hass.states.async_entity_ids("binary_sensor") == [
        "binary_sensor.prometheus_health"
    ]


async def test_a_health_check_added_later_gets_its_sensor(hass, poll, daemon):
    daemon.run("nginx", health="healthy")
    await poll()
    assert hass.states.get("binary_sensor.nginx_health").state == "off"


async def test_a_health_check_that_was_removed_is_unknown(hass, poll, daemon):
    daemon.run("prometheus")
    await poll()
    assert hass.states.get("binary_sensor.prometheus_health").state == "unknown"
