"""Parser of the memory figures of a stats sample."""

from typing import TYPE_CHECKING

from .json_values import read_number, read_object

if TYPE_CHECKING:
    from ...models import JsonObject

_BYTES_PER_MEGABYTE = 1024 * 1024


def parse_memory(stats: JsonObject) -> tuple[float | None, float | None]:
    """Return the memory in use and the limit of the container, in megabytes."""
    memory = read_object(stats, "memory_stats")
    usage = read_number(memory, "usage")
    limit = read_number(memory, "limit")
    if usage is None or limit is None:
        return None, None
    return (
        round((usage - _page_cache(memory, usage)) / _BYTES_PER_MEGABYTE, 1),
        round(limit / _BYTES_PER_MEGABYTE, 1),
    )


def _page_cache(memory: JsonObject, usage: float) -> float:
    """
    Return the page cache to leave out of the usage, as ``docker stats`` does.

    cgroup v1 reports it as ``total_inactive_file`` and cgroup v2 as
    ``inactive_file``; the CLI only subtracts it when it is below the usage.
    """
    details = read_object(memory, "stats")
    for key in ("total_inactive_file", "inactive_file"):
        page_cache = read_number(details, key)
        if page_cache is not None and page_cache < usage:
            return page_cache
    return 0
