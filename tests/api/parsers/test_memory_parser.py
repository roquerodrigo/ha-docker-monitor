import pytest

from custom_components.docker_monitor.api.parsers.memory_parser import parse_memory


@pytest.mark.parametrize(
    ("details", "usage"),
    [
        ({}, 100.0),
        ({"inactive_file": 10485760}, 90.0),
        ({"total_inactive_file": 20971520, "inactive_file": 10485760}, 80.0),
        ({"inactive_file": 209715200}, 100.0),
        ({"cache": 10485760}, 100.0),
        (None, 100.0),
    ],
)
def test_the_page_cache_is_left_out_like_docker_stats_does(details, usage):
    stats = {
        "memory_stats": {"usage": 104857600, "limit": 1073741824, "stats": details}
    }
    assert parse_memory(stats) == (usage, 1024.0)


@pytest.mark.parametrize(
    "stats",
    [{}, {"memory_stats": {"usage": 104857600}}, {"memory_stats": {"limit": 1}}],
)
def test_an_incomplete_sample_has_no_usage(stats):
    assert parse_memory(stats) == (None, None)
