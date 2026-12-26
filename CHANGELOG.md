# Changelog

## [2.0.0](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.5.1...v2.0.0) (2026-12-26)

This release requires Home Assistant 2026.12.3 or newer, restores entities of returning containers, and improves connection handling, error messages and diagnostics privacy.

### Breaking changes

- Home Assistant 2026.12.3 or newer is now required, so update Home Assistant before installing this version. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))

### Improvements

- The aiodocker library is now pinned to version 0.27.0, replacing the previous minimum of 0.23.0. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Setup and update errors are now translated, explain the cause, such as a refused request, and no longer quote the host address. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- The setup, reconfiguration and options forms now describe their fields. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Diagnostics no longer include the host address, entry title, device name suffix or image registries. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- An entry still named after its address is now renamed when the address is reconfigured. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Debug logging enabled from the integration page now includes messages from the aiodocker library. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))

### Bug fixes

- Containers that return after their device was removed now get their entities back without reloading the integration. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- An outage of the Docker host no longer causes devices of recently missing containers to be removed. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- A container recreated with another image now shows the current image on its device. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- A Docker host that stops answering no longer freezes the updates of its entry. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Unexpected answers from Docker no longer leave a connection open on each attempt to set up the integration. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Reconfigured entries, including those changed earlier, now block adding their new address twice and allow adding the old one again. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Reconfiguring a Docker host now reloads its entry once instead of twice. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Addresses with an invalid port or an unclosed IPv6 bracket are now reported as invalid instead of causing errors. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Addresses with an uppercase scheme, such as TCP://, are now accepted. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Devices can now be deleted while their entry is not loaded, instead of ending in an error. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Diagnostics can now be downloaded when the integration failed to set up. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))
- Browsers now load the updated dashboard card whenever its content changes, instead of keeping a cached copy. ([#96](https://github.com/roquerodrigo/ha-docker-monitor/pull/96))

## [1.5.1](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.5.0...v1.5.1) (2026-11-26)

### Bug fixes

- A single container that failed to answer, for example on a timeout or when recreated mid-refresh, no longer makes every container unavailable; only that container's entities are affected and the change is logged once. ([#89](https://github.com/roquerodrigo/ha-docker-monitor/pull/89))
- Debug logging no longer writes CPU and memory lines for every container on each refresh, keeping the debug log small and readable. ([#90](https://github.com/roquerodrigo/ha-docker-monitor/pull/90))

## [1.5.0](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.4.1...v1.5.0) (2026-11-25)

### Improvements

- The Docker Monitor dashboard card now uses native Home Assistant components: tile-style container cards, a segmented control for filter and sort, press feedback, keyboard access and closer theme matching. ([#86](https://github.com/roquerodrigo/ha-docker-monitor/pull/86))

## [1.4.1](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.4.0...v1.4.1) (2026-11-15)

### Bug fixes

- Containers of unnamed buildx builders, such as those created on every CI job by docker/setup-buildx-action, are no longer added as devices, which stops leftover statistics without a matching entity. ([#76](https://github.com/roquerodrigo/ha-docker-monitor/pull/76))

## [1.4.0](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.3.2...v1.4.0) (2026-11-15)

Docker Monitor can now monitor remote Docker hosts and adds uptime, image and image tag sensors plus a device name suffix option.

### New features

- Remote Docker hosts can now be monitored: the Docker host field accepts a socket path or a tcp, http or https URL, and the integration can be added once per host. ([#71](https://github.com/roquerodrigo/ha-docker-monitor/pull/71))
- Each container device gains Uptime, Image and Image tag sensors, with the image sensors shown as diagnostics. ([#74](https://github.com/roquerodrigo/ha-docker-monitor/pull/74))
- A new Device name suffix option appends a suffix to every container name, as container @ suffix, so containers of different hosts can be told apart. ([#72](https://github.com/roquerodrigo/ha-docker-monitor/pull/72))

### Improvements

- Requests to the Docker Engine now time out after 30 seconds, so an unresponsive host makes its entities unavailable instead of stalling updates. ([#71](https://github.com/roquerodrigo/ha-docker-monitor/pull/71))
- Existing entries are migrated automatically, with the stored socket path converted to a unix URL. ([#71](https://github.com/roquerodrigo/ha-docker-monitor/pull/71))

### Bug fixes

- The device manufacturer for images from a registry with a port, such as localhost:5000/app:2.0, is no longer shown truncated as localhost. ([#74](https://github.com/roquerodrigo/ha-docker-monitor/pull/74))

## [1.3.2](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.3.1...v1.3.2) (2026-11-08)

### Improvements

- Setting up the integration is faster. CPU and memory sensors now show values a couple of seconds after startup instead of during setup. ([#66](https://github.com/roquerodrigo/ha-docker-monitor/pull/66))

## [1.3.1](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.3.0...v1.3.1) (2026-10-02)


### Bug Fixes

* **coordinator:** remove stale devices with async_remove_device ([2e98393](https://github.com/roquerodrigo/ha-docker-monitor/commit/2e98393f7fbee92937dd2754b8861e4592705ca0))

## [1.3.0](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.2.0...v1.3.0) (2026-10-01)


### Features

* add bundled Lovelace card for containers ([fb9f5f5](https://github.com/roquerodrigo/ha-docker-monitor/commit/fb9f5f5f5f4a4f6bc81448fb6f5187f575d2b160))
* **card:** add in-card sort buttons with direction toggle ([3c3897b](https://github.com/roquerodrigo/ha-docker-monitor/commit/3c3897bc43b8e83f446e52d49db07df1dbd055fc))
* **card:** open the container device page on click ([c2a430f](https://github.com/roquerodrigo/ha-docker-monitor/commit/c2a430f0cb44ad98fb084eb54fea30f01ac8cadf))
* **card:** scale the CPU and memory bars by what the container can use ([8014d45](https://github.com/roquerodrigo/ha-docker-monitor/commit/8014d45c6d5fc79824b4ee2f496a381cf02c11c9))
* **coordinator:** remove devices of containers deleted from Docker ([10f1f14](https://github.com/roquerodrigo/ha-docker-monitor/commit/10f1f14fb0f079ae10ff8c993c48a2eccb061a3b))


### Bug Fixes

* **api:** exclude the page cache from memory usage as docker stats does ([c3a5ad1](https://github.com/roquerodrigo/ha-docker-monitor/commit/c3a5ad1ec2a2b7ac300c02e5a49a512adaf811e7))


### Dependencies

* **deps:** bump actions/checkout in the github-actions group ([8a04a52](https://github.com/roquerodrigo/ha-docker-monitor/commit/8a04a523949bedea4b311a27646e7adc1b6ff47e))
* **deps:** bump anyio from 4.13.0 to 4.14.2 ([85c326e](https://github.com/roquerodrigo/ha-docker-monitor/commit/85c326eb42e4847024b09a078f7e4c5cea886f1e))
* **deps:** bump pip from 26.1.2 to 26.2 ([2aa0eb5](https://github.com/roquerodrigo/ha-docker-monitor/commit/2aa0eb53cd6da0c2720c57d0d810bc6f5688b50e))
* **deps:** bump pip from 26.2 to 26.2.1 ([a5af867](https://github.com/roquerodrigo/ha-docker-monitor/commit/a5af8676c3cf00d92892c739a29bb304b91119c0))


### Development Dependencies

* **deps-dev:** bump ruff ([294ccb4](https://github.com/roquerodrigo/ha-docker-monitor/commit/294ccb4f45e129b27edd80f007504fbd3d2c7b59))
* **deps-dev:** bump ruff in the python-deps group ([d787dc7](https://github.com/roquerodrigo/ha-docker-monitor/commit/d787dc7eaa4d0ff5af3e391d72cd79dff13d1a3e))
* **deps-dev:** bump ruff in the python-deps group ([d056e4f](https://github.com/roquerodrigo/ha-docker-monitor/commit/d056e4f7de5eadab23563fbb6f92faab2e09905c))
* **deps-dev:** bump ruff in the python-deps group ([d5eda79](https://github.com/roquerodrigo/ha-docker-monitor/commit/d5eda79812b68107a75f73e173d7f43fe2ba33b6))


### Documentation

* add GitHub Sponsors button and support section ([3749cd2](https://github.com/roquerodrigo/ha-docker-monitor/commit/3749cd2b8f24985a1983c159efcc5cef3df6b97b))
* refresh CLAUDE.md ([aea7588](https://github.com/roquerodrigo/ha-docker-monitor/commit/aea7588bc6c7990c56dc4a37be948a19d05c80e2))


### Build System

* **release:** bump uv.lock through release-please ([613a56b](https://github.com/roquerodrigo/ha-docker-monitor/commit/613a56b3ff75e7a5f8bececa37e90aa3adccd67c))

## [1.2.0](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.1.1...v1.2.0) (2026-08-24)


### Features

* **hacs:** ship the install zip with every release ([3159b6d](https://github.com/roquerodrigo/ha-docker-monitor/commit/3159b6d32448e6eeda716d8352b1bdd2d75d6e41))


### Development Dependencies

* **deps-dev:** bump the python-deps group across 1 directory with 3 updates ([64a6c16](https://github.com/roquerodrigo/ha-docker-monitor/commit/64a6c166dc884ef64d06aba78cf24135af8bd5c6))


### Documentation

* normalize README header layout ([6841b6e](https://github.com/roquerodrigo/ha-docker-monitor/commit/6841b6e0f52d449b5bc5cd4e87d24e805eab180b))

## [1.1.1](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.1.0...v1.1.1) (2026-08-07)


### Bug Fixes

* create health sensors late, keep hex-named containers, type stats helpers ([adddefe](https://github.com/roquerodrigo/ha-docker-monitor/commit/adddefe27716465e2baf8bb2fc7931553d3f08d3))
* harden the aiodocker client lifecycle ([c91962f](https://github.com/roquerodrigo/ha-docker-monitor/commit/c91962f37a7258458985fad5cfb6b632bfce4aee))


### Dependencies

* bump homeassistant to 2026.8.0 with its paired test harness ([2e1e39c](https://github.com/roquerodrigo/ha-docker-monitor/commit/2e1e39cb737d54bbcdb0e1f0937a744d30b1d617))


### Development Dependencies

* **deps-dev:** bump ruff ([749b2a3](https://github.com/roquerodrigo/ha-docker-monitor/commit/749b2a337a5142b196d4165c7004d0b62b7b57d3))


### Documentation

* make CODE_STYLE and CLAUDE describe the actual codebase ([6d00b69](https://github.com/roquerodrigo/ha-docker-monitor/commit/6d00b697c2f96a9f262288b5c9255bc9946deb02))
* update CLAUDE.md ([cb763a1](https://github.com/roquerodrigo/ha-docker-monitor/commit/cb763a1d24dcdac5231a74e2abd3807201a7f054))


### Continuous Integration

* assign open issues and pull requests to the repository owner ([b309ac4](https://github.com/roquerodrigo/ha-docker-monitor/commit/b309ac44077f7721a79bdbcb674174cb576c64eb))
* call the shared auto-assign workflow instead of duplicating it ([a722ae7](https://github.com/roquerodrigo/ha-docker-monitor/commit/a722ae7f4ddd86b12c9c45cae341259d0191aa75))
* drop the auto-assign job now handled by its own workflow ([9995c67](https://github.com/roquerodrigo/ha-docker-monitor/commit/9995c678b3d2680446e96529fc616d7b047213ec))
* drop the blank line left by the removed job ([1a3a574](https://github.com/roquerodrigo/ha-docker-monitor/commit/1a3a574da1d016533eb19be911c3a9e93634412f))
* run checks on pull requests targeting any branch ([f826340](https://github.com/roquerodrigo/ha-docker-monitor/commit/f826340866c62166a54a47038da08dc9bf24dffe))
* run code scanning on pull requests targeting any branch ([0b8b028](https://github.com/roquerodrigo/ha-docker-monitor/commit/0b8b0285af8264ad0f919b831cc1efc7c801a9cb))
* split the CI workflow into one file per concern ([0e3b07c](https://github.com/roquerodrigo/ha-docker-monitor/commit/0e3b07ca7aecffe272fef6ed920998021618a6d3))
* split the CI workflow into one file per concern ([3605f54](https://github.com/roquerodrigo/ha-docker-monitor/commit/3605f545a3629f8f3b5821997d54f22380a8940f))
* split the CI workflow into one file per concern ([a50e92f](https://github.com/roquerodrigo/ha-docker-monitor/commit/a50e92f16de2a5d4b9b83e574a2af6d4b58ff37e))


### Miscellaneous Chores

* align developer tooling with the actual repo layout ([00a9312](https://github.com/roquerodrigo/ha-docker-monitor/commit/00a931275aa91455f32d692cecc083fcd7536608))
* **deps-dev:** bump pre-commit ([f07a265](https://github.com/roquerodrigo/ha-docker-monitor/commit/f07a2655771dca16ce30b954fe8901dfb86f01f9))
* **deps-dev:** bump ruff in the python-deps group ([a13f3ef](https://github.com/roquerodrigo/ha-docker-monitor/commit/a13f3ef1eb97bb1912d65ef040c902623a2373f1))
* **deps-dev:** bump ruff to 0.16.0 ([2b452b1](https://github.com/roquerodrigo/ha-docker-monitor/commit/2b452b13d320a9e98b742aa26ea0c8d8523b50be))
* move CI to the shared workflows repository ([0131f8e](https://github.com/roquerodrigo/ha-docker-monitor/commit/0131f8ec22ca1ddb2f7904c4b033fea697f9aab5))
* release on every conventional commit type ([617964c](https://github.com/roquerodrigo/ha-docker-monitor/commit/617964c9c75003944c7fe0a94549f0e1c8c53ae2))

## [1.1.0](https://github.com/roquerodrigo/ha-docker-monitor/compare/v1.0.0...v1.1.0) (2026-07-15)


### Features

* allow removing stale devices from the UI ([#8](https://github.com/roquerodrigo/ha-docker-monitor/issues/8)) ([88a9523](https://github.com/roquerodrigo/ha-docker-monitor/commit/88a9523b26ff1dc20fda8194f978d29710318357))

## 1.0.0 (2026-06-01)


### Features

* Docker Monitor integration for Home Assistant ([eb8f20c](https://github.com/roquerodrigo/ha-docker-monitor/commit/eb8f20cdb3489600a953335cc69b216ab01efdef))

## Changelog
