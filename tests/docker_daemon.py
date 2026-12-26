"""A Docker Engine API with invented containers, served on the loopback."""

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING
from unittest.mock import patch

import aiodocker
from aiohttp import web

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable

MEGABYTE = 1024 * 1024
API_VERSION = "1.47"


class DockerDaemon:
    """
    Answer the requests the integration makes, the way Docker does.

    ``failures`` maps the end of a request path to the answer it gets instead,
    and ``frozen`` holds the ends of the paths that get none until the thaw;
    ``waiting`` is set when a request gets there.
    """

    def __init__(self) -> None:
        self.containers: dict[str, dict] = {}
        self.failures: dict[str, Callable[[], web.Response]] = {}
        self.frozen: set[str] = set()
        self.waiting = asyncio.Event()
        self.requests: list[str] = []
        self.clients: list[aiodocker.Docker] = []
        self._runner: web.AppRunner | None = None
        self._port = 0
        self._thawed = asyncio.Event()

    @property
    def url(self) -> str:
        return f"tcp://127.0.0.1:{self._port}"

    @property
    def open_clients(self) -> list[aiodocker.Docker]:
        return [client for client in self.clients if not client.session.closed]

    def run(
        self,
        name: str,
        *,
        image: str = "nginx:1.27",
        health: str | None = None,
        state: str = "running",
    ) -> None:
        self.containers[name] = {
            "Id": f"{len(self.containers) + 1:064x}",
            "Name": f"/{name}",
            "Config": {"Image": image},
            "State": {
                "Status": state,
                "StartedAt": "2026-11-10T17:30:18.347365324Z",
                **({} if health is None else {"Health": {"Status": health}}),
            },
        }

    def stop(self, name: str) -> None:
        self.containers[name]["State"]["Status"] = "exited"

    def start(self, name: str) -> None:
        self.containers[name]["State"]["Status"] = "running"

    def fail(self, ending: str, status: int = 500) -> None:
        self.failures[ending] = lambda: web.json_response(
            {"message": "refused"}, status=status
        )

    def thaw(self) -> None:
        """Answer every request that is waiting."""
        self.frozen.clear()
        self._thawed.set()

    def answer(self, ending: str, body) -> None:
        self.failures[ending] = lambda: web.json_response(body)

    async def async_start(self) -> None:
        app = web.Application(middlewares=[self._answer])
        app.router.add_get("/version", self._version)
        app.router.add_get(f"/v{API_VERSION}/version", self._version)
        app.router.add_get(f"/v{API_VERSION}/containers/json", self._list)
        app.router.add_get(f"/v{API_VERSION}/containers/{{name}}/json", self._inspect)
        app.router.add_get(f"/v{API_VERSION}/containers/{{name}}/stats", self._stats)
        self._runner = web.AppRunner(app, shutdown_timeout=1)
        await self._runner.setup()
        await web.TCPSite(self._runner, "127.0.0.1", self._port).start()
        self._port = self._runner.addresses[0][1]

    async def async_stop(self) -> None:
        """Go offline; a later start answers on the same address."""
        self.thaw()
        await self._runner.cleanup()

    @web.middleware
    async def _answer(self, request: web.Request, handler) -> web.StreamResponse:
        self.requests.append(request.path)
        if any(request.path.endswith(ending) for ending in self.frozen):
            self.waiting.set()
            await self._thawed.wait()
        for ending, build_answer in self.failures.items():
            if request.path.endswith(ending):
                answer = build_answer()
                return await answer(request) if callable(answer) else answer
        return await handler(request)

    async def _version(self, _: web.Request) -> web.Response:
        return web.json_response({"Version": "27.5.1", "ApiVersion": API_VERSION})

    async def _list(self, _: web.Request) -> web.Response:
        return web.json_response(
            [
                {
                    "Id": container["Id"],
                    "Names": [container["Name"]],
                    "State": container["State"]["Status"],
                }
                for container in self.containers.values()
            ]
        )

    def _find(self, request: web.Request) -> dict:
        reference = request.match_info["name"]
        for name, container in self.containers.items():
            if reference in (name, container["Id"]):
                return container
        raise web.HTTPNotFound(
            text='{"message": "No such container"}', content_type="application/json"
        )

    async def _inspect(self, request: web.Request) -> web.Response:
        return web.json_response(self._find(request))

    async def _stats(self, request: web.Request) -> web.Response:
        self._find(request)
        return web.json_response(
            {
                "cpu_stats": {
                    "cpu_usage": {"total_usage": 200},
                    "system_cpu_usage": 2000,
                    "online_cpus": 4,
                },
                "precpu_stats": {
                    "cpu_usage": {"total_usage": 100},
                    "system_cpu_usage": 1000,
                },
                "memory_stats": {
                    "usage": 100 * MEGABYTE,
                    "limit": 1024 * MEGABYTE,
                    "stats": {"inactive_file": 10 * MEGABYTE},
                },
            }
        )


@asynccontextmanager
async def serve(daemons: dict[str, DockerDaemon]) -> AsyncGenerator[None]:
    """Serve each daemon at the address the integration believes it talks to."""
    docker = aiodocker.Docker

    def connect(url, **kwargs):
        daemon = daemons[url]
        client = docker(url=daemon.url, **kwargs)
        daemon.clients.append(client)
        return client

    for daemon in daemons.values():
        await daemon.async_start()
    with patch("aiodocker.Docker", side_effect=connect):
        yield
    for daemon in daemons.values():
        await daemon.async_stop()
