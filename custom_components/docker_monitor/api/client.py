"""Client of the Docker Engine API, over a socket or the network."""

import asyncio
from typing import TYPE_CHECKING

import aiodocker
import aiohttp

from ..const import REQUEST_TIMEOUT
from .exceptions import (
    DockerMonitorApiClientCommunicationError,
    DockerMonitorApiClientError,
)
from .parsers import parse_container, parse_container_states

if TYPE_CHECKING:
    from ..models import DockerMonitorContainer


class DockerMonitorApiClient:
    """Async client that talks to the Docker Engine over a socket or TCP."""

    def __init__(self, docker_host_url: str) -> None:
        """Initialize."""
        self._docker_host_url = docker_host_url
        self._docker: aiodocker.Docker | None = None

    async def async_connect(self) -> None:
        """
        Open a connection to the Docker daemon and verify it responds.

        ``aiodocker.Docker(...)`` is lazy — constructing it never touches
        the daemon — so a bad address only surfaces on the first request.
        Issue a lightweight ``version()`` here so an unreachable daemon
        fails fast at connect time (which is what the config flow relies on
        to validate the address).
        """
        try:
            docker = aiodocker.Docker(
                url=self._docker_host_url,
                timeout=aiohttp.ClientTimeout(
                    total=REQUEST_TIMEOUT.total_seconds(),
                ),
            )
        except ValueError as exception:
            msg = f"Failed to connect to Docker at {self._docker_host_url}: {exception}"
            raise DockerMonitorApiClientCommunicationError(msg) from exception
        try:
            await docker.version()
        except (aiodocker.DockerError, OSError, ValueError) as exception:
            await docker.close()
            msg = f"Failed to connect to Docker at {self._docker_host_url}: {exception}"
            raise DockerMonitorApiClientCommunicationError(msg) from exception
        self._docker = docker

    async def async_close(self) -> None:
        """Close the connection."""
        if self._docker is not None:
            await self._docker.close()
            self._docker = None

    async def async_list_container_states(self) -> dict[str, str]:
        """Return the state of every named container, stopped ones included."""
        try:
            containers = await self._client.containers.list(all=True)
        except (aiodocker.DockerError, OSError) as exception:
            msg = f"Failed to list containers: {exception}"
            raise DockerMonitorApiClientCommunicationError(msg) from exception
        return parse_container_states(containers)

    async def async_get_container(
        self, name: str, *, include_stats: bool = True
    ) -> DockerMonitorContainer:
        """
        Return a container and, unless skipped, its resource use.

        Docker holds a stats request for about a second to take the second sample
        its CPU figure needs, so skipping it leaves CPU and memory as ``None`` in
        exchange for an almost instant answer.
        """
        try:
            container = await self._client.containers.get(name)
            if include_stats:
                samples, inspection = await asyncio.gather(
                    container.stats(stream=False),
                    container.show(),
                )
            else:
                samples, inspection = [], await container.show()
        except (aiodocker.DockerError, OSError) as exception:
            msg = f"Failed to get data for container {name}: {exception}"
            raise DockerMonitorApiClientCommunicationError(msg) from exception
        return parse_container(name, inspection, samples[0] if samples else {})

    @property
    def _client(self) -> aiodocker.Docker:
        """Return the active Docker client or raise."""
        if self._docker is None:
            msg = "Docker client is not connected"
            raise DockerMonitorApiClientError(msg)
        return self._docker
