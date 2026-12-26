"""
Contract with the installations that already exist.

Nothing here can change without a migration: these are identifiers stored in the
registries of Home Assistant, attributes read by automations and by the card, and
the URL stored in the dashboards.
"""

from http import HTTPStatus
from unittest.mock import patch

import aiodocker
import pytest
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from tests.docker_daemon import DockerDaemon

SOCKET_URL = "unix:///var/run/docker.sock"
REMOTE_URL = "tcp://192.0.2.10:2375"
STORED_CARD_URL = "/docker_monitor/docker-monitor-card.js?v=1.4.0"
ATTRIBUTION = {"attribution": "Data provided by Docker Engine API"}

LOCAL_CONTAINERS = {
    "grafana": {"image": "grafana/grafana:11.3.0", "health": "healthy"},
    "nginx": {"image": "nginx"},
    "postgres": {"image": "localhost:5000/postgres:17", "health": "starting"},
    "redis": {"image": "redis:7.4@sha256:abc123", "health": "unhealthy"},
}
REMOTE_CONTAINERS = {
    "traefik": {"image": "traefik@sha256:abc123", "health": "healthy"},
    "uptime-kuma": {"image": "louislam/uptime-kuma:1"},
    "vaultwarden": {"image": "vaultwarden/server:1.32.5"},
}
SENSORS = {
    "cpu": "cpu",
    "memory": "memory",
    "uptime": "uptime",
    "image": "image",
    "image_tag": "image_tag",
}


@pytest.fixture
async def daemons(socket_enabled, enable_custom_integrations):
    """Serve one Docker for each address the entries hold."""
    daemons = {}
    runners = []
    for url, containers in (
        (SOCKET_URL, LOCAL_CONTAINERS),
        (REMOTE_URL, REMOTE_CONTAINERS),
    ):
        daemon = daemons[url] = DockerDaemon()
        for container, description in containers.items():
            daemon.run(container, **description)
        daemon.run("backup", state="exited")
        daemon.run("myproject-backup-run-a1b2c3d4e5f6")
        runners.append(await daemon.async_start())
    docker = aiodocker.Docker

    def connect(url, **kwargs):
        return docker(url=daemons[url].url, **kwargs)

    with patch("aiodocker.Docker", side_effect=connect):
        yield daemons
    for runner in runners:
        await runner.cleanup()


@pytest.fixture
async def existing_entries(hass, daemons):
    """Entries of a previous version, with a container renamed by the user."""
    assert await async_setup_component(hass, "lovelace", {})
    resources = hass.data[LOVELACE_DATA].resources
    await resources.async_get_info()
    await resources.async_create_item({"res_type": "module", "url": STORED_CARD_URL})

    local = MockConfigEntry(
        domain="docker_monitor",
        title="Home server",
        data={"docker_host": SOCKET_URL},
        unique_id="unix_var_run_docker_sock",
        version=2,
    )
    remote = MockConfigEntry(
        domain="docker_monitor",
        title=REMOTE_URL,
        data={"docker_host": REMOTE_URL},
        options={"scan_interval": 30.0, "device_name_suffix": "NAS"},
        unique_id="tcp_192_0_2_10_2375",
        version=2,
    )
    local.add_to_hass(hass)
    remote.add_to_hass(hass)

    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=local.entry_id,
        identifiers={("docker_monitor", "nginx")},
    )
    devices.async_update_device(device.id, name_by_user="Web server")
    er.async_get(hass).async_get_or_create(
        "sensor",
        "docker_monitor",
        f"{local.entry_id}_nginx_cpu",
        config_entry=local,
        device_id=device.id,
        suggested_object_id="web_server_load",
    )

    assert await async_setup_component(hass, "docker_monitor", {})
    await hass.async_block_till_done(wait_background_tasks=True)
    return local, remote


async def test_the_entries_still_load(existing_entries):
    local, remote = existing_entries
    assert local.state is ConfigEntryState.LOADED
    assert remote.state is ConfigEntryState.LOADED
    assert (local.version, remote.version) == (2, 2)
    assert local.title == "Home server"
    assert local.unique_id == "unix_var_run_docker_sock"
    assert local.data == {"docker_host": SOCKET_URL}
    assert local.options == {}
    assert remote.title == REMOTE_URL
    assert remote.unique_id == "tcp_192_0_2_10_2375"
    assert remote.data == {"docker_host": REMOTE_URL}
    assert remote.options == {"scan_interval": 30.0, "device_name_suffix": "NAS"}


async def test_the_first_version_still_migrates(hass, daemons):
    entry = MockConfigEntry(
        domain="docker_monitor",
        title="/var/run/docker.sock",
        data={"socket_path": "/var/run/docker.sock"},
        unique_id="var_run_docker_sock",
        version=1,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.version == 2
    assert entry.data == {"docker_host": SOCKET_URL}
    assert entry.title == SOCKET_URL
    assert entry.unique_id == "unix_var_run_docker_sock"
    assert er.async_get(hass).async_get_entity_id(
        "sensor", "docker_monitor", f"{entry.entry_id}_grafana_cpu"
    )


async def test_entities_keep_their_identity(hass, existing_entries):
    registry = er.async_get(hass)
    for entry, containers, suffix in zip(
        existing_entries,
        (LOCAL_CONTAINERS, REMOTE_CONTAINERS),
        ("", "_nas"),
        strict=True,
    ):
        expected = set()
        for name, description in containers.items():
            prefix = name.replace("-", "_") + suffix
            if name == "nginx":
                prefix = "web_server"
            for key, object_id in SENSORS.items():
                entity_id = f"sensor.{prefix}_{object_id}"
                if (name, key) == ("nginx", "cpu"):
                    entity_id = "sensor.web_server_load"
                expected.add((entity_id, f"{entry.entry_id}_{name}_{key}", key))
            if "health" in description:
                expected.add(
                    (
                        f"binary_sensor.{prefix}_health",
                        f"{entry.entry_id}_{name}_health",
                        "health",
                    )
                )
        assert {
            (entity.entity_id, entity.unique_id, entity.translation_key)
            for entity in er.async_entries_for_config_entry(registry, entry.entry_id)
        } == expected


async def test_devices_keep_their_identity(hass, existing_entries):
    registry = dr.async_get(hass)
    assert {
        (
            *device.identifiers,
            device.name,
            device.name_by_user,
            device.manufacturer,
            device.sw_version,
        )
        for entry in existing_entries
        for device in dr.async_entries_for_config_entry(registry, entry.entry_id)
    } == {
        (
            ("docker_monitor", "grafana"),
            "grafana",
            None,
            "grafana/grafana",
            "grafana/grafana:11.3.0",
        ),
        (("docker_monitor", "nginx"), "nginx", "Web server", "nginx", "nginx"),
        (
            ("docker_monitor", "postgres"),
            "postgres",
            None,
            "localhost:5000/postgres",
            "localhost:5000/postgres:17",
        ),
        (
            ("docker_monitor", "redis"),
            "redis",
            None,
            "redis",
            "redis:7.4@sha256:abc123",
        ),
        (
            ("docker_monitor", "traefik"),
            "traefik @ NAS",
            None,
            "traefik",
            "traefik@sha256:abc123",
        ),
        (
            ("docker_monitor", "uptime-kuma"),
            "uptime-kuma @ NAS",
            None,
            "louislam/uptime-kuma",
            "louislam/uptime-kuma:1",
        ),
        (
            ("docker_monitor", "vaultwarden"),
            "vaultwarden @ NAS",
            None,
            "vaultwarden/server",
            "vaultwarden/server:1.32.5",
        ),
    }


@pytest.mark.parametrize(
    ("entity_id", "value", "attributes"),
    [
        (
            "sensor.web_server_load",
            "40.0",
            {
                "friendly_name": "Web server CPU",
                "icon": "mdi:cpu-64-bit",
                "online_cpus": 4,
                "state_class": "measurement",
                "unit_of_measurement": "%",
            },
        ),
        (
            "sensor.grafana_memory",
            "90.0",
            {
                "device_class": "data_size",
                "friendly_name": "grafana Memory",
                "icon": "mdi:memory",
                "memory_limit_mb": 1024.0,
                "state_class": "measurement",
                "unit_of_measurement": "MB",
            },
        ),
        (
            "sensor.vaultwarden_nas_uptime",
            "2026-11-10T17:30:18+00:00",
            {
                "device_class": "timestamp",
                "friendly_name": "vaultwarden @ NAS Uptime",
                "icon": "mdi:timer-outline",
            },
        ),
        (
            "sensor.postgres_image",
            "localhost:5000/postgres",
            {"friendly_name": "postgres Image", "icon": "mdi:docker"},
        ),
        (
            "sensor.web_server_image_tag",
            "latest",
            {"friendly_name": "Web server Image tag", "icon": "mdi:tag-outline"},
        ),
        (
            "sensor.traefik_nas_image_tag",
            "unknown",
            {"friendly_name": "traefik @ NAS Image tag", "icon": "mdi:tag-outline"},
        ),
        (
            "binary_sensor.grafana_health",
            "off",
            {
                "device_class": "problem",
                "friendly_name": "grafana Health",
                "icon": "mdi:heart-pulse",
            },
        ),
        (
            "binary_sensor.postgres_health",
            "on",
            {
                "device_class": "problem",
                "friendly_name": "postgres Health",
                "icon": "mdi:heart-pulse",
            },
        ),
        (
            "binary_sensor.redis_health",
            "on",
            {
                "device_class": "problem",
                "friendly_name": "redis Health",
                "icon": "mdi:heart-pulse",
            },
        ),
    ],
)
async def test_state_and_attributes(
    hass, existing_entries, entity_id, value, attributes
):
    state = hass.states.get(entity_id)
    assert state.state == value
    assert state.attributes == ATTRIBUTION | attributes


async def test_the_stored_card_resource_is_reused(hass, existing_entries):
    [resource] = hass.data[LOVELACE_DATA].resources.async_items()
    assert resource["type"] == "module"
    assert resource["url"].startswith("/docker_monitor/docker-monitor-card.js?v=")
    assert resource["url"] != STORED_CARD_URL


async def test_the_card_keeps_its_url_and_type(hass_client_no_auth, existing_entries):
    client = await hass_client_no_auth()
    response = await client.get("/docker_monitor/docker-monitor-card.js")
    assert response.status == HTTPStatus.OK
    card = await response.text()
    assert 'customElements.define("docker-monitor-card", DockerMonitorCard);' in card
    assert 'entry.platform !== "docker_monitor"' in card
