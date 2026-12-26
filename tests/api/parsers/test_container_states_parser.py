import pytest

from custom_components.docker_monitor.api.parsers import parse_container_states


def test_stopped_containers_are_listed_and_generated_names_are_not():
    assert parse_container_states(
        [
            {"Names": ["/prometheus"], "State": "running"},
            {"Names": ["/grafana", "/alias"], "State": "exited"},
            {"Names": ["/a1b2c3d4e5f6a1b2"], "State": "running"},
        ]
    ) == {"prometheus": "running", "grafana": "exited"}


@pytest.mark.parametrize("container", [{}, {"Names": []}, {"Names": None}])
def test_a_container_without_a_name_is_skipped(container):
    assert parse_container_states([container]) == {}


def test_a_container_without_a_state_is_listed():
    assert parse_container_states([{"Names": ["/prometheus"]}]) == {"prometheus": ""}
