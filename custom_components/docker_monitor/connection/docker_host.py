"""Address of the Docker Engine the integration talks to."""

from urllib.parse import urlsplit

from homeassistant.util import slugify

from ..const import SUPPORTED_DOCKER_HOST_SCHEMES


class DockerMonitorDockerHost:
    """
    A Docker Engine address: a local socket or a remote daemon.

    Accepts the ``DOCKER_HOST`` forms (``unix:///var/run/docker.sock``,
    ``tcp://192.168.1.10:2375``) plus a bare socket path, which is read as a
    ``unix://`` URL so a path and its URL identify the same daemon.
    """

    def __init__(self, address: str) -> None:
        """Initialize with the address the user typed."""
        address = address.strip()
        if address.startswith("/"):
            address = f"unix://{address}"
        scheme, separator, location = address.partition("://")
        self._url = f"{scheme.lower()}{separator}{location}"

    @property
    def url(self) -> str:
        """Return the normalized URL."""
        return self._url

    @property
    def unique_id(self) -> str:
        """Return the config entry unique ID for this daemon."""
        return slugify(self._url)

    @property
    def is_supported(self) -> bool:
        """Return whether the client can connect to a URL like this one."""
        try:
            parts = urlsplit(self._url)
            # Only reading the port validates it.
            _ = parts.port
        except ValueError:
            return False
        if parts.scheme not in SUPPORTED_DOCKER_HOST_SCHEMES:
            return False
        return bool(parts.path) if parts.scheme == "unix" else bool(parts.hostname)
