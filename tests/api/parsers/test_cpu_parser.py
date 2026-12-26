import pytest

from custom_components.docker_monitor.api.parsers.cpu_parser import (
    parse_cpu_percent,
    parse_online_cpus,
)


def _stats(total: float, system: float, online_cpus: float | None = 4) -> dict:
    return {
        "cpu_stats": {
            "cpu_usage": {"total_usage": total},
            "system_cpu_usage": system,
            "online_cpus": online_cpus,
        },
        "precpu_stats": {
            "cpu_usage": {"total_usage": 100},
            "system_cpu_usage": 1000,
        },
    }


def test_one_full_cpu_is_one_hundred_percent():
    assert parse_cpu_percent(_stats(200, 2000)) == 40.0
    assert parse_cpu_percent(_stats(350, 2000)) == 100.0


def test_an_idle_container_uses_nothing():
    assert parse_cpu_percent(_stats(100, 2000)) == 0


@pytest.mark.parametrize(
    "stats",
    [
        {},
        {"cpu_stats": [], "precpu_stats": []},
        {"cpu_stats": {}, "precpu_stats": {}},
        _stats(100, 1000),
        _stats(200, 500),
        _stats(200, 2000, online_cpus=0),
        _stats(200, 2000, online_cpus=None),
    ],
)
def test_an_incomplete_sample_has_no_usage(stats):
    assert parse_cpu_percent(stats) is None


@pytest.mark.parametrize(
    ("stats", "online_cpus"),
    [
        ({"cpu_stats": {"online_cpus": 4}}, 4),
        ({"cpu_stats": {"online_cpus": 0}}, None),
        ({"cpu_stats": {}}, None),
        ({}, None),
    ],
)
def test_online_cpus(stats, online_cpus):
    assert parse_online_cpus(stats) == online_cpus
