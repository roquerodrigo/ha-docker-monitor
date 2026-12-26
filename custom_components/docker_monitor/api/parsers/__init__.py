"""Parsers that turn the answers of Docker into models."""

from .container_parser import parse_container
from .container_states_parser import parse_container_states

__all__ = ["parse_container", "parse_container_states"]
