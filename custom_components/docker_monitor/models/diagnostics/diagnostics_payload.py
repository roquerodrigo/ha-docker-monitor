"""Payload of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..json_types import JsonObject
    from .diagnostics_entry import DockerMonitorDiagnosticsEntry


class DockerMonitorDiagnosticsPayload(TypedDict):
    """Payload of the diagnostics dump."""

    entry: DockerMonitorDiagnosticsEntry
    containers: list[JsonObject] | None
