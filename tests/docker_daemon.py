"""A Docker Engine API with invented containers, served on the loopback."""

import asyncio

from aiohttp import web

MEGABYTE = 1024 * 1024


class DockerDaemon:
    """
    Answer the requests the integration makes, the way Docker does.

    ``failures`` maps the end of a request path to the status it answers with, and
    ``frozen`` holds the ends of the paths that never get an answer.
    """

    def __init__(self) -> None:
        self.port = 0
        self.containers: dict[str, dict] = {}
        self.failures: dict[str, int] = {}
        self.frozen: set[str] = set()
        self.requests: list[str] = []
        self.thaw = asyncio.Event()

    @property
    def url(self) -> str:
        return f"tcp://127.0.0.1:{self.port}"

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

    async def async_start(self) -> web.AppRunner:
        app = web.Application(middlewares=[self._answer])
        app.router.add_get("/version", self._version)
        app.router.add_get("/v1.47/containers/json", self._list)
        app.router.add_get("/v1.47/containers/{name}/json", self._inspect)
        app.router.add_get("/v1.47/containers/{name}/stats", self._stats)
        app.router.add_get("/v1.47/version", self._version)
        runner = web.AppRunner(app, shutdown_timeout=0)
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", self.port).start()
        self.port = runner.addresses[0][1]
        return runner

    @web.middleware
    async def _answer(self, request: web.Request, handler) -> web.StreamResponse:
        self.requests.append(request.path)
        if any(request.path.endswith(ending) for ending in self.frozen):
            await self.thaw.wait()
        for ending, status in self.failures.items():
            if request.path.endswith(ending):
                return web.json_response({"message": "refused"}, status=status)
        return await handler(request)

    async def _version(self, _: web.Request) -> web.Response:
        return web.json_response({"Version": "27.5.1", "ApiVersion": "1.47"})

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
