import pytest

from custom_components.docker_monitor.api.parsers.generated_name import (
    is_generated_name,
)


@pytest.mark.parametrize(
    "name",
    [
        "myproject-backup-run-a1b2c3d4e5f6",
        "346ee219ec9f346ee219ec9f",
        "buildx_buildkit_builder-0b020b48-b05c-406d-9c8b-9c21eb99cc630",
    ],
)
def test_names_of_throwaway_containers(name):
    assert is_generated_name(name)


@pytest.mark.parametrize(
    "name",
    [
        "prometheus",
        "monitoring-prometheus-1",
        "some-service-a1b2c3d4e5f6",
        "myproject-backup-run-a1b2",
        "buildx_buildkit_ci-builder0",
        "buildx_buildkit_builder-0b020b48-b05c-406d-9c8b-9c21eb99cc63",
    ],
)
def test_names_somebody_chose(name):
    assert not is_generated_name(name)
