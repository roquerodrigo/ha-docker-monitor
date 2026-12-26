"""Options persisted on the config entry."""

from typing import TypedDict


class DockerMonitorOptionsData(TypedDict, total=False):
    """Options persisted on the config entry; older entries hold a float interval."""

    scan_interval: float
    device_name_suffix: str
