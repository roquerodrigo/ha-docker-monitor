"""Migrations of what a config entry persists."""

from .socket_path import migrate_socket_path

__all__ = ["migrate_socket_path"]
