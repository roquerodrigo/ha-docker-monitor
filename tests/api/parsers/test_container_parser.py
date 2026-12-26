from datetime import UTC, datetime

import pytest

from custom_components.docker_monitor.api.parsers import parse_container
from custom_components.docker_monitor.models import (
    DockerMonitorContainer,
    DockerMonitorImage,
)

INSPECTION = {
    "Id": "346ee219ec9fabcdef123456",
    "Config": {"Image": "prom/prometheus:v2.53.0"},
    "State": {
        "Status": "running",
        "Health": {"Status": "healthy"},
        "StartedAt": "2026-11-10T17:30:18.347365324Z",
    },
}
STATS = {
    "cpu_stats": {
        "cpu_usage": {"total_usage": 200},
        "system_cpu_usage": 2000,
        "online_cpus": 4,
    },
    "precpu_stats": {
        "cpu_usage": {"total_usage": 100},
        "system_cpu_usage": 1000,
    },
    "memory_stats": {
        "usage": 104857600,
        "limit": 1073741824,
        "stats": {"inactive_file": 0},
    },
}


def test_a_whole_answer():
    assert parse_container("prometheus", INSPECTION, STATS) == DockerMonitorContainer(
        name="prometheus",
        container_id="346ee219ec9f",
        image=DockerMonitorImage(
            reference="prom/prometheus:v2.53.0",
            repository="prom/prometheus",
            tag="v2.53.0",
        ),
        status="running",
        health_status="healthy",
        started_at=datetime(2026, 11, 10, 17, 30, 18, 347365, tzinfo=UTC),
        cpu_percent=40.0,
        online_cpus=4,
        memory_usage_mb=100.0,
        memory_limit_mb=1024.0,
    )


def test_what_docker_leaves_out_is_none():
    assert parse_container("prometheus", {}, {}) == DockerMonitorContainer(
        name="prometheus",
        container_id=None,
        image=None,
        status=None,
        health_status=None,
        started_at=None,
        cpu_percent=None,
        online_cpus=None,
        memory_usage_mb=None,
        memory_limit_mb=None,
    )


@pytest.mark.parametrize(
    "started_at", ["0001-01-01T00:00:00Z", "not a timestamp", "", None]
)
def test_a_container_that_never_started(started_at):
    inspection = {"State": {"Status": "created", "StartedAt": started_at}}
    assert parse_container("prometheus", inspection, {}).started_at is None
