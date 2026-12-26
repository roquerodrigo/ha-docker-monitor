# Code Style Guide

Style conventions for the `ha-docker-monitor` project. Before committing,
run `scripts/lint` — or the underlying commands directly:
`uv run ruff format --check .`, `uv run ruff check .`,
`uv run mypy custom_components/docker_monitor` and `uv run pytest`
(with the 90 % coverage gate). All must exit cleanly.

**Always read this file before adding or restructuring code.**

## Language

- Code is written in **English**: file names, class names, function names,
  variable names, dictionary keys, identifier strings.
- The conversation language with the user can be Portuguese or anything else;
  what is committed to disk stays English.
- User-facing strings live in `custom_components/docker_monitor/translations/{en,pt-BR}.json`
  only — never hardcoded in Python.

## File organization

- **The root of the integration holds only the modules Home Assistant looks up
  by name** (`__init__.py`, `config_flow.py`, `diagnostics.py`), plus `const.py`.
  Everything else lives in a package named after its concept:

  | Package | Holds |
  |---|---|
  | `api/` | `client.py`, `parsers/` (what Docker answers to model) and `exceptions/` |
  | `card/` | the registration of the card, whose file is in `www/` |
  | `connection/` | the address of a Docker host |
  | `coordinators/` | one coordinator per file |
  | `devices/` | what keeps the device registry in line with the containers |
  | `entities/` | the base entity of a container, and what adds the entities |
  | `flows/` | the options flow and one form schema builder per file |
  | `migrations/` | one file per change of what a config entry stores |
  | `models/` | the data types, grouped by subject (`config/`, `container/`, `diagnostics/`) |
  | `sensor/`, `binary_sensor/` | one entity per file, and `__init__.py` with `PARALLEL_UPDATES` and `async_setup_entry` |

- **One top-level class per file, with no exceptions**: entities, models,
  TypedDicts and exceptions. A platform is a package even with a single entity.
- Group by concept, then by kind. Split a package that starts to mix two
  subjects, and do not repeat its name in the files inside it.
- A package re-exports in `__init__.py` what the outside uses.
- A helper function lives in the file of the class that uses it, or in a file
  named after what it does. `type` aliases live next to the model they
  describe; the JSON ones are in `models/json_types.py`.
- **`__init__.py` of the integration package** wires `async_setup_entry`,
  `async_migrate_entry`, `async_unload_entry`, `async_remove_entry`,
  `async_remove_config_entry_device` and nothing else.

## Models

- A model is a **clean value**: `@dataclass(frozen=True, slots=True)` with
  fields, and at most properties that only read them.
- No conversion inside it (`from_api`, `to_dict`), no I/O and no Home Assistant.
  A parser in `api/parsers/` turns what Docker answers into the model. A missing
  value is `None`, never 0 or an empty string.
- `TypedDict` only for what really is JSON: the entry data, the options, the
  diagnostics and the dashboard resources.

## Entities: one class per entity

- **One class per entity.** Every entity gets its own dedicated class — never
  share a generic class parameterized by an `EntityDescription` subclass with
  callable fields like `value_fn` or `action_fn`. Encode the entity's behaviour
  directly in its class via `@property` and class-level `_attr_*` constants, and
  name it `DockerMonitor<Name><Platform>` (e.g. `DockerMonitorCpuSensor`,
  `DockerMonitorHealthBinarySensor`).
- The reason: each entity is a discrete contract; mixing them through a
  generic class hides the contract behind indirection and discourages per-entity
  refinement (icons, state attributes, custom logic).
- **Everything that describes an entity is declared in its class**, the icon
  included: `_attr_icon` when it is fixed, an `icon` property when it follows
  the state. Only names and state labels live elsewhere, in `translations/`,
  because each language has its own. There is no `icons.json`.

## Naming

- Public classes are prefixed with `DockerMonitor`.
- Concrete platform entities end with the entity type:
  `DockerMonitorCpuSensor`, `DockerMonitorHealthBinarySensor`.
- Exception classes end with `Error`: `DockerMonitorApiClientError`,
  `…CommunicationError`, `…ResponseError`.
- Private attributes / functions are prefixed with `_`.

## Typing

**Strict typing. No generics, no `Any`.** Mypy (`uv run mypy custom_components/docker_monitor`) enforces this.

Banned: `typing.Any`, `object` as a value type, bare `dict` / `list` / `tuple` /
`set`, `dict[str, Any]`, `Mapping[str, Any]`.

Required:

- Frozen dataclasses for the models and `TypedDict` for persisted JSON (see
  "Models").
- Named `type` aliases for recursive / shared shapes — `JsonPrimitive`,
  `JsonValue`, `JsonObject` in `models/json_types.py`.
- `frozenset[str]` / `tuple[str, ...]` for fixed string collections.
- `cast("TypedDictName", value)` at HA framework boundaries that hand us a
  permissive type (e.g. `entry.data` is `MappingProxyType[str, Any]`).

When narrowing an HA-provided callback signature (e.g. `async_step_user`),
mypy reports `[override]` (Liskov violation). Add `# type: ignore[override]`
with a one-line comment explaining the deliberate narrowing — see
`config_flow.py` for the canonical example.

## Properties and `__init__`

- **A fixed value is an `_attr_*` constant of the class; a value that can change
  is a `@property`.** `translation_key`, `icon`, `device_class` and units are
  constants. `unique_id`, `device_info`, `available` and the state are
  properties. `sensor/cpu_sensor.py` is the example.
- **Never assign `_attr_*` in `__init__` or in a method.** State the entity owns
  itself is a private field read by a property.
- When the body of `__init__` would only call `super().__init__(...)`, omit
  `__init__` entirely and let Python inherit the parent.

## Imports

- No `from __future__ import annotations`. Python 3.14 evaluates annotations
  only when they are read, so a name imported under `TYPE_CHECKING` needs no
  quotes. Quotes remain in `cast("Name", value)` and in the brackets of a base
  class.
- Relative imports (`from .module import …`, `from ..models import …`) are the
  convention, and `TID252` is ignored for the whole project.
- Move type-only imports into a `TYPE_CHECKING` block (Ruff `TC001`/`TC003`).
- `noqa` comments are reserved for unavoidable framework constraints (e.g.
  `# noqa: ARG001` for HA-framework callback parameters that must exist but go
  unused). Document the reason inline. Never silence to "make ruff happy" — fix
  the underlying code.

## Docstrings

- Every public class, function, method (including `@property`) and `__init__`
  has a docstring. Ruff enforces this via `D102`/`D107`.
- A single sentence is usually enough. Describe the *contract* or the *why*,
  not the obvious implementation.
- Module-level docstring at the top of every `.py` file.
- Avoid restating the type — the signature already does that.

## Comments

- Default to **no comments**. Add one only when the *why* is not obvious from
  the code: a hidden constraint, a workaround, a subtle invariant, or a
  deliberate type-system override.
- Never describe *what* the code does — well-named identifiers handle that.
- **No section dividers** like `# --- API payloads ---` to group related
  declarations. If a file has so many sections that you feel the need for
  visual separators, split it into multiple files instead.

## Logging

- Each module uses the package-level `LOGGER` from `const.py`
  (`LOGGER: Logger = getLogger(__package__)`); never call `logging.getLogger(...)`
  ad-hoc.
- Use **lazy `%`-formatting**, never f-strings — they force string interpolation
  even when the level is filtered:

  ```python
  LOGGER.warning("Refresh failed: %s", exception)   # ✓
  LOGGER.warning(f"Refresh failed: {exception}")    # ✗
  ```

- Levels:
  - `debug` — successful fetch summaries, every-poll diagnostics.
  - `info` — a container that became unavailable or came back, a device removed.
  - `warning` — recoverable failures (transient API error, falling back).
  - `error` / `exception` — unrecoverable in current cycle; pair `exception`
    with caught exceptions inside `except` blocks for full tracebacks.
- Never log the address of a Docker host. The messages of aiodocker carry it, so
  the API client writes its own and raises them `from None`. What the
  diagnostics redact does not appear in the log either.

## Error messages

- Format: `"Failed to <verb> <object>: <cause>"` where `<cause>` is a short
  reason. Keep them short and grep-able.
- Validate before creating the entry: `config_flow._async_validate` lists the
  containers of the host, so the form points at the bad address.
- Wrap raw upstream errors, and answers with an unexpected shape, at the API
  client boundary (`_client_errors` in `api/client.py`); everything above only
  catches this hierarchy:

  ```
  DockerMonitorApiClientError               an answer the integration does not understand
    ├── DockerMonitorApiClientCommunicationError   no connection, or no answer in time
    └── DockerMonitorApiClientResponseError        Docker, or a proxy, answered with an error
  ```

- An error Home Assistant shows (`UpdateFailed`, `ConfigEntryError`) carries a
  `translation_key`, with the text under `exceptions` in `translations/`.

## Coordinator and runtime data

- State lives on `entry.runtime_data: DockerMonitorData`
  (`models/runtime_data.py`), never in `hass.data`. It holds only what the
  platforms and the diagnostics read, so the API client stays in the coordinator.
- `entry.runtime_data` does not exist on an entry that is not loaded. A hook that
  can run on one checks `entry.state is ConfigEntryState.LOADED` first.
- The coordinator returns the running containers as a mapping of
  `DockerMonitorContainer` by name.
- Register the release of a resource before using it: `async_setup_entry` passes
  `client.async_close` to `entry.async_on_unload` before the first refresh,
  because a failed setup never runs `async_unload_entry`.
- `always_update=False`: frozen dataclasses compare by value, so Home Assistant
  skips the state writes when nothing changed.
- There is no `ConfigEntryAuthFailed` path — the Docker Engine API has no
  credentials.

## Config / options / diagnostics / repairs

- `config_flow.py` carries the `user` and `reconfigure` steps, sharing one
  `_async_validate` helper and the schema builder in
  `flows/docker_host_schema.py`. There is no reauth flow — the Docker Engine API
  is unauthenticated.
- `flows/options_flow.py` holds the single `DockerMonitorOptionsFlow` class, an
  `OptionsFlowWithReload`. New options keys go into the
  `DockerMonitorOptionsData` TypedDict in `models/config/options_data.py`.
- `diagnostics.py` returns `DockerMonitorDiagnosticsPayload`. Sensitive keys go
  into the `TO_REDACT: frozenset[str]` constant. The entry title is left out,
  because it is the address of the host, and so is the registry of each image.
- There is no `repairs.py`; the integration surfaces no recoverable condition
  that warrants a repair flow. Don't add one speculatively.

## Translations

- Two locales: `en.json` and `pt-BR.json`. `tests/test_translations.py`
  parametrizes over every locale and fails if their nested key sets diverge.
- Options strings live under `options.step.init.data`; flow strings under
  `config.step.<step_id>`, `config.error` and `config.abort`; entity names
  under `entity.<platform>.<key>.name`; errors shown to the user under
  `exceptions.<key>.message`. Every form field has a `data_description`.

## HACS publishing requirements

[Home Assistant Autopilot](https://github.com/marketplace/actions/home-assistant-autopilot)
validates the repository shape on every push: `hassfest`, the catalog checks of
the [Home Assistant Marketplace](https://contributors.home-assistant.io/marketplace/),
`hacs.json` and the versions it declares. Every check must stay green:

- **One integration per repository**, located in `custom_components/<domain>/`.
- `manifest.json` must declare `domain`, `name`, `version`, `documentation`,
  `issue_tracker`, `codeowners`. The `version` key is **mandatory for custom
  integrations** (omit it in core integrations only) and must parse as
  `AwesomeVersion` — CalVer or SemVer.
- `hacs.json` at the repo root pins the minimum HA core via the
  `homeassistant` key, always the latest release (see `CLAUDE.md`).
- `manifest.json` pins `aiodocker` to one exact version, the one the `dev` group
  installs, and names its logger in `loggers`.
- Brand assets ship **in this repo** under `custom_components/<domain>/brand/`
  — `icon.png`, `logo.png` (+ `@2x` variants) and `icon.svg`. Bundling them
  in-repo is enough: Home Assistant serves this directory directly.
- A `README.md` at the repo root is required; HACS surfaces it as the
  integration description.

[Release Autopilot](https://github.com/marketplace/actions/release-autopilot) tags a release each time the
release pull request merges into `main`; HACS surfaces the five most recent
GitHub releases to users, so keep the changelog grep-able.

## Pre-commit hooks

`pre-commit` is a dev dependency (`pyproject.toml`) and `.pre-commit-config.yaml`
runs the lint commands (ruff format, ruff check, mypy) as local `uv run`
hooks, so the hook tools are always the versions pinned in `pyproject.toml`.
Install once per clone:

```bash
pre-commit install
```

The hooks run the same gates as CI on every commit. Skip them only on
emergency `git commit --no-verify` and immediately re-run `scripts/lint`
(or the direct commands).

## Conventional commits

All commits follow [Conventional Commits](https://www.conventionalcommits.org/),
which Release Autopilot parses to bump the version and write the release notes
and `CHANGELOG.md`:

| Type | Meaning | Bump |
|---|---|---|
| `feat` | New feature | minor |
| `fix` | Bug fix | patch |
| `perf` | Performance improvement | patch |
| `deps` | Dependency bump | patch |
| `docs` | Documentation only | none |
| `refactor` | Refactor without behavior change | none |
| `test` | Test-only change | none |
| `ci` | CI / tooling change | none |
| `chore` | Anything else (rarely) | none |

- Subject line: imperative mood, lowercase, no trailing period.
- Use scopes when useful: `fix(sensor): map non-enum interface values to None`.
- A `BREAKING CHANGE:` footer (or `!` after type) bumps the major version.

## Linting and verification

- Ruff configuration lives in `pyproject.toml` (`[tool.ruff]`) with `select = ["ALL"]`.
- Mypy configuration lives in `pyproject.toml` (`[tool.mypy]`). Run both with
  `uv run ruff check .` and `uv run mypy custom_components/docker_monitor`.
- After every change run `scripts/lint`, or the direct commands:
  `uv run ruff format --check .`, `uv run ruff check .`,
  `uv run mypy custom_components/docker_monitor` and `uv run pytest`.
  Both gates mirror CI.
- Tests live in `tests/`, mirroring the production layout. They run the whole
  integration against `tests/docker_daemon.py`, a Docker Engine API with invented
  containers served on the loopback, instead of mocking the client.
  `tests/test_compatibility.py` pins what existing installations have stored:
  changing it takes a migration. The 90 % coverage
  gate (`pyproject.toml`, `[tool.pytest.ini_options]`) prevents untested code
  from sneaking in. When a test
  exercises a state that is impossible under the new types, update or remove
  it — never weaken the type to satisfy the test.
