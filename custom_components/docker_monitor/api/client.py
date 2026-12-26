"""Client of the Docker Engine API, over a socket or the network."""

import asyncio
import os
from contextlib import contextmanager
from typing import TYPE_CHECKING

import aiodocker
import aiohttp

from ..const import REQUEST_TIMEOUT
from .exceptions import (
    DockerMonitorApiClientCommunicationError,
    DockerMonitorApiClientError,
    DockerMonitorApiClientResponseError,
)
from .parsers import parse_container, parse_container_states

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ..models import DockerMonitorContainer

_NO_CONNECTION_STATUS = 900


class DockerMonitorApiClient:
    """Read the containers of one Docker host."""

    def __init__(self, docker_host_url: str) -> None:
        """Open the client, which only connects on the first request."""
        self._timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT.total_seconds())
        try:
            self._docker = aiodocker.Docker(url=docker_host_url, timeout=self._timeout)
        except ValueError:
            msg = "Failed to open the client: the address is not supported"
            raise DockerMonitorApiClientError(msg) from None

    async def async_close(self) -> None:
        """Close every connection."""
        await self._docker.close()

    async def async_list_container_states(self) -> dict[str, str]:
        """Return the state of every named container, stopped ones included."""
        with _client_errors("Failed to list the containers"):
            return parse_container_states(await self._docker.containers.list(all=True))

    async def async_get_container(
        self, name: str, *, include_stats: bool = True
    ) -> DockerMonitorContainer:
        """
        Return a container and, unless skipped, its resource use.

        Docker holds a stats request for about a second to take the second sample
        its CPU figure needs, so skipping it leaves CPU and memory as ``None`` in
        exchange for an almost instant answer.
        """
        with _client_errors(f"Failed to fetch container {name}"):
            container = self._docker.containers.container(name)
            if not include_stats:
                return parse_container(name, await container.show(), {})
            inspection, samples = await asyncio.gather(
                container.show(),
                # The library drops the timeout of the client for this request.
                container.stats(stream=False, timeout=self._timeout),
            )
            return parse_container(name, inspection, samples[0] if samples else {})


@contextmanager
def _client_errors(failure: str) -> Iterator[None]:
    """
    Turn whatever goes wrong with a request, or with its answer, into our errors.

    They are raised ``from None`` and never quote the library, whose messages
    carry the address of the host.
    """
    try:
        yield
    except TimeoutError:
        msg = f"{failure}: no answer in {REQUEST_TIMEOUT.total_seconds():g} s"
        raise DockerMonitorApiClientCommunicationError(msg) from None
    except aiodocker.DockerError as exception:
        if exception.status != _NO_CONNECTION_STATUS:
            msg = f"{failure}: HTTP {exception.status}"
            raise DockerMonitorApiClientResponseError(msg) from None
        msg = f"{failure}: {_connection_problem(exception.__context__)}"
        raise DockerMonitorApiClientCommunicationError(msg) from None
    except (aiohttp.ClientError, OSError) as exception:
        msg = f"{failure}: {type(exception).__name__}"
        raise DockerMonitorApiClientCommunicationError(msg) from None
    except KeyError, TypeError, ValueError:
        msg = f"{failure}: unexpected answer"
        raise DockerMonitorApiClientError(msg) from None


def _connection_problem(exception: BaseException | None) -> str:
    """Name the problem the system reported, such as a socket without permission."""
    if isinstance(exception, aiohttp.ClientConnectorError):
        error_number = exception.os_error.errno
        # A negative number comes from the name resolution, not from the system.
        if error_number is not None and error_number > 0:
            return os.strerror(error_number)
    return "Docker is unreachable"
