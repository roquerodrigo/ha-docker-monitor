"""Dashboard resource of Lovelace."""

from typing import TypedDict


class DockerMonitorDashboardResource(TypedDict):
    """Dashboard resource, as the resource collection of Lovelace stores it."""

    id: str
    url: str
