"""Typed reads of a JSON object; a missing or mistyped value is ``None``."""

from collections.abc import Mapping
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...models import JsonObject


def read_object(payload: JsonObject, key: str) -> JsonObject:
    """Return the object under a key, empty when there is none."""
    value = payload.get(key)
    return value if isinstance(value, Mapping) else {}


def read_text(payload: JsonObject, key: str) -> str | None:
    """Return the text under a key, or ``None`` when it is missing or empty."""
    value = payload.get(key)
    return value if isinstance(value, str) and value else None


def read_number(payload: JsonObject, key: str) -> float | None:
    """Return the number under a key."""
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return value
