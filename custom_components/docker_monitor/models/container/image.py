"""Image a container was created from."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DockerMonitorImage:
    """Image a container was created from; a digest or a bare image id has no tag."""

    reference: str
    repository: str
    tag: str | None
