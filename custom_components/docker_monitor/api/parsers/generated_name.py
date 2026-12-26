"""Names nobody chose for a container."""

import re

_HASH = r"[0-9a-f]{12,}"
_GENERATED_NAME = re.compile(
    rf"{_HASH}"
    rf"|.*-run-{_HASH}"
    r"|buildx_buildkit_builder-"
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\d+",
)


def is_generated_name(name: str) -> bool:
    """
    Tell whether a tool generated the name of a throwaway container.

    Three shapes match: names that look like a container id, Compose one-off
    containers (``<project>-<service>-run-<hash>``) and the BuildKit nodes of
    unnamed buildx builders (``buildx_buildkit_builder-<uuid><node index>``, one
    per CI job). A name that only ends in something like a hash stays visible,
    and so does the node of a builder that was given a name.
    """
    return _GENERATED_NAME.fullmatch(name) is not None
