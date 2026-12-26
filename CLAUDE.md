# CLAUDE.md

Guidance for Claude Code (claude.ai/code) agents working in this repository.

## Always read `CODE_STYLE.md` first

Before creating, renaming or restructuring any file/class/function, **read [`CODE_STYLE.md`](./CODE_STYLE.md)**. It is the single source of truth for conventions: language, file organisation, naming, typing, properties vs `__init__`, imports, docstrings, comments, coordinator pattern, repairs/diagnostics layout, translations, lint workflow.

For user-facing topics (installation, configuration, entities, options), see [`README.md`](./README.md).

This file deliberately avoids restating those rules — it only adds:

1. The verification workflow agents must run after every change.
2. The architectural reasoning that is not obvious from `CODE_STYLE.md` alone.

## Verification workflow

**After every code change, always run lint then tests, in that order, before declaring the task done.** Run `scripts/lint` (a thin wrapper chaining the same five tools, but running `ruff format` and `ruff check --fix` in their auto-fixing form) or the check-only commands directly:

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy custom_components/docker_monitor
uv run pytest
node --check custom_components/docker_monitor/www/docker-monitor-card.js
```

- Lint runs `ruff format`, `ruff check` and `mypy` — all configured in `pyproject.toml`. Fix any failure and re-run before moving on.
- The bundled Lovelace card is plain JavaScript with no Python gate; `node --check` is its syntax check (CI runs the same command).
- `pytest` enforces a **90 % coverage gate** (`--cov-fail-under` in `pyproject.toml`).

Both gates mirror CI (`.github/workflows/ci.yml`). Skip this only when the change literally cannot affect lint or tests (e.g., README-only edits).

## Home Assistant version

The repository always runs on the **latest stable** Home Assistant. Check PyPI and bump before any other change. The version is written in three places that must be equal, and `tests/test_versions.py` fails when they are not:

1. `pyproject.toml` `[dependency-groups] dev`: `homeassistant==<X.Y.Z>`.
2. The same group: `pytest-homeassistant[bluetooth]==<X.Y.Z>`. Home Assistant publishes the harness with its own version number. The `bluetooth` extra pins `habluetooth`, which the harness patches: without it, a new lock resolves an incompatible release and every test fails.
3. `hacs.json`: `"homeassistant": "<X.Y.Z>"`, the minimum HACS enforces.

`pytest` and `pytest-asyncio` are not pinned directly, because the harness pins them; `pytest-cov` is, because it does not.

`aiodocker` is pinned to one exact version in `manifest.json` and in the `dev` group, and the same test keeps the two equal. Home Assistant neither ships nor constrains it. Its version only has to accept the `aiohttp` that Home Assistant pins.

## Architecture

The integration follows the HA `DataUpdateCoordinator` pattern; the packages are listed in `CODE_STYLE.md`. `models/` never imports `api/` or `coordinators/` at runtime, only under `TYPE_CHECKING`, which is what keeps the packages free of import cycles.

### Address of a host

- `connection/docker_host.py` normalizes what the user types: a bare socket path becomes a `unix://` URL and the scheme goes to lower case, so two spellings of one daemon share a unique id. `ssh://` is refused because aiodocker needs `asyncssh` for it, which the manifest does not require.
- The unique id is derived from the address, because the address is the only identity available: `GET /info` returns an id of the daemon, but the read-only proxy the README recommends refuses it. `async_step_reconfigure` therefore moves the unique id with the address, and both steps also compare the stored addresses, which covers an entry whose id is outdated.
- The entry version is 2.2. `migrations/socket_path.py` brings version 1, which stored `socket_path`, to 2.1, and `migrations/host_unique_id.py` brings 2.1, whose unique id could be of an earlier address, to 2.2. A minor version keeps a downgrade possible.
- There is no reauth flow: the Docker Engine API takes no credentials over a socket or plain TCP.

### API client

- `DockerMonitorApiClient` owns one `aiodocker.Docker`, created in the constructor and closed by `async_close`. aiodocker connects on the first request, so the probe of the config flow and of the setup is a real container list.
- `_client_errors` turns every failure into the hierarchy described in `CODE_STYLE.md`. aiodocker reports "no connection" as a `DockerError` with status 900.
- **aiodocker drops the timeout of the client for stats requests**, so that call passes its own. Without it a host that freezes in the middle of a refresh stops the coordinator for good.
- Docker holds a stats request for about a second to take the second sample of the CPU. The first refresh skips it so the entry sets up at once, and `async_setup_entry` leaves a full refresh running in the background: CPU and memory are unknown until it lands.

### Refreshing

- The coordinator fetches every running container at once. A limit would stretch the refresh well past the scan interval, since each one takes about a second.
- **A container that fails affects only itself**: it is left out of that refresh, its entities become unavailable, and the transition is logged once each way. `UpdateFailed` is for when the list fails or every running container does. This also absorbs a container recreated between the list and its inspection.
- There is no grace period for an outage of the host: a monitor that kept showing the last figures of a host that is down would hide what it is there to show.

### Devices and entities

- Containers are identified by name, which survives a recreation. `device_name_suffix` changes only the device **name**; identifiers and unique ids ignore it.
- `DockerMonitorStaleDeviceRemover` removes the device of a container Docker no longer has, after `STALE_DEVICE_GRACE_PERIOD`: `docker compose up` deletes a container before recreating it. The wait is kept in memory and counts at most one polling interval between two answers, since an outage proves nothing: a host that fails now and then still loses its stale devices, only later. A stopped container still exists and keeps its device.
- Removing a device removes its entities, whoever does it. `DockerMonitorContainerEntityAdder` asks the entity registry whenever a container returns, and adds what is missing. Taking "I have seen this name" for "its entities exist" leaves the container without entities until a reload.
- Home Assistant reads `device_info` only when an entity is added, so `async_update_device_images` pushes the image of a recreated container to its device.
- There is no update listener. `DockerMonitorOptionsFlow` extends `OptionsFlowWithReload`, and reconfigure reloads through `async_update_reload_and_abort`; a listener next to them reloads the entry twice.

### Bundled Lovelace card

- `www/docker-monitor-card.js` is a zero-build web component. `card/registration.py` serves `www/` under `STATIC_URL_PREFIX` and registers the card as a Lovelace **dashboard resource**, with the integration version and a fingerprint of the file in the URL. It falls back to `add_extra_js_url` only when the resources are managed in YAML.
- `async_setup_entry` registers it before contacting Docker, so a host that is offline does not take the card from the dashboards. `async_remove_entry` drops the resource with the last entry. The manifest declares `http` and `lovelace` as dependencies so both are set up first.
- The card finds containers in `hass.entities` by `platform == "docker_monitor"` and matches entities by `translation_key` (`cpu`, `memory`, `health`), so those keys, and the `online_cpus` and `memory_limit_mb` attributes its bars are measured against, are a contract with the card.
