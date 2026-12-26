"""Parser of the CPU figures of a stats sample."""

from typing import TYPE_CHECKING

from .json_values import read_number, read_object

if TYPE_CHECKING:
    from ...models import JsonObject


def parse_cpu_percent(stats: JsonObject) -> float | None:
    """
    Return the CPU usage, where 100 % is one fully used CPU.

    This is the ``docker stats`` formula: the share of the CPU time of the host
    the container took between the two samples, times the number of CPUs.
    """
    current = read_object(stats, "cpu_stats")
    previous = read_object(stats, "precpu_stats")
    container_time = _difference(
        read_object(current, "cpu_usage"),
        read_object(previous, "cpu_usage"),
        "total_usage",
    )
    host_time = _difference(current, previous, "system_cpu_usage")
    online_cpus = parse_online_cpus(stats)
    if (
        container_time is None
        or host_time is None
        or host_time <= 0
        or online_cpus is None
    ):
        return None
    return round(container_time / host_time * online_cpus * 100, 2)


def parse_online_cpus(stats: JsonObject) -> int | None:
    """Return the number of CPUs the container can use."""
    online_cpus = read_number(read_object(stats, "cpu_stats"), "online_cpus")
    return int(online_cpus) if online_cpus and online_cpus > 0 else None


def _difference(current: JsonObject, previous: JsonObject, key: str) -> float | None:
    end = read_number(current, key)
    start = read_number(previous, key)
    return None if end is None or start is None else end - start
