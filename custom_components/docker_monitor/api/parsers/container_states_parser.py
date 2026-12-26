"""Parser of the container list."""

from typing import TYPE_CHECKING

from .generated_name import is_generated_name

if TYPE_CHECKING:
    from collections.abc import Iterable

    from aiodocker.containers import DockerContainer

    from ...models import JsonValue


def parse_container_states(containers: Iterable[DockerContainer]) -> dict[str, str]:
    """Return the state of every container somebody named, by container name."""
    states: dict[str, str] = {}
    for container in containers:
        name = _read_name(container)
        if name is None or is_generated_name(name):
            continue
        try:
            states[name] = container["State"]
        except KeyError:
            states[name] = ""
    return states


def _read_name(container: DockerContainer) -> str | None:
    """Return the primary name, which Docker lists with a leading slash."""
    try:
        names: JsonValue = container["Names"]
    except KeyError:
        return None
    if not isinstance(names, list) or not names or not isinstance(names[0], str):
        return None
    return names[0].lstrip("/")
