"""Entry section of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..json_types import JsonObject


class DockerMonitorDiagnosticsEntry(TypedDict):
    """Entry section of the diagnostics dump."""

    version: int
    minor_version: int
    domain: str
    data: JsonObject
    options: JsonObject
