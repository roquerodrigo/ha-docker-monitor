"""Parser of a running container."""

from collections.abc import Mapping
from typing import TYPE_CHECKING

from homeassistant.util import dt as dt_util

from ...models import DockerMonitorContainer
from .cpu_parser import parse_cpu_percent, parse_online_cpus
from .image_parser import parse_image
from .json_values import read_object, read_text
from .memory_parser import parse_memory

if TYPE_CHECKING:
    from datetime import datetime

    from ...models import JsonValue

_SHORT_ID_LENGTH = 12
_NEVER_STARTED_YEAR = 1


def parse_container(
    name: str, inspection: JsonValue, stats: JsonValue
) -> DockerMonitorContainer:
    """
    Return the container in an inspection and in a sample of its resource use.

    Raises ``TypeError`` when either is not an object.
    """
    if not isinstance(inspection, Mapping) or not isinstance(stats, Mapping):
        msg = "not an object"
        raise TypeError(msg)
    state = read_object(inspection, "State")
    container_id = read_text(inspection, "Id")
    image = read_text(read_object(inspection, "Config"), "Image")
    memory_usage_mb, memory_limit_mb = parse_memory(stats)
    return DockerMonitorContainer(
        name=name,
        container_id=container_id[:_SHORT_ID_LENGTH] if container_id else None,
        image=parse_image(image) if image else None,
        status=read_text(state, "Status"),
        health_status=read_text(read_object(state, "Health"), "Status"),
        started_at=_parse_started_at(read_text(state, "StartedAt")),
        cpu_percent=parse_cpu_percent(stats),
        online_cpus=parse_online_cpus(stats),
        memory_usage_mb=memory_usage_mb,
        memory_limit_mb=memory_limit_mb,
    )


def _parse_started_at(text: str | None) -> datetime | None:
    """
    Return when the container last started, or ``None`` when it never did.

    Docker reports a container that never started as ``0001-01-01T00:00:00Z``.
    """
    started_at = dt_util.parse_datetime(text) if text else None
    if started_at is None or started_at.year == _NEVER_STARTED_YEAR:
        return None
    return started_at
