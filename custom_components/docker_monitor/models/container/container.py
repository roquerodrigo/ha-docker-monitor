"""Running container of a Docker host."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from .image import DockerMonitorImage


@dataclass(frozen=True, slots=True)
class DockerMonitorContainer:
    """Running container of a Docker host, as it was at one refresh."""

    name: str
    container_id: str | None
    image: DockerMonitorImage | None
    status: str | None
    health_status: str | None
    started_at: datetime | None
    cpu_percent: float | None
    online_cpus: int | None
    memory_usage_mb: float | None
    memory_limit_mb: float | None
