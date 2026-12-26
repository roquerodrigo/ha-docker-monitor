"""Migrations of what a config entry persists."""

from .host_unique_id import migrate_host_unique_id
from .socket_path import migrate_socket_path

__all__ = ["migrate_host_unique_id", "migrate_socket_path"]
