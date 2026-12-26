"""Config flow for docker_monitor."""

from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.core import callback

from .api import (
    DockerMonitorApiClient,
    DockerMonitorApiClientCommunicationError,
    DockerMonitorApiClientError,
)
from .connection import DockerMonitorDockerHost
from .const import CONFIG_ENTRY_VERSION, DOMAIN, LOGGER
from .flows import DockerMonitorOptionsFlow, build_docker_host_schema

if TYPE_CHECKING:
    from .models import DockerMonitorConfigData, DockerMonitorConfigEntry


class DockerMonitorFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow for Docker Monitor."""

    VERSION = CONFIG_ENTRY_VERSION

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: DockerMonitorConfigEntry,  # noqa: ARG004 -- part of the signature Home Assistant calls
    ) -> DockerMonitorOptionsFlow:
        """Return the options flow handler."""
        return DockerMonitorOptionsFlow()

    # Home Assistant declares ``dict[str, Any] | None`` for the input of the
    # steps; the narrower type is what the form schema guarantees.
    async def async_step_user(  # type: ignore[override]
        self,
        user_input: DockerMonitorConfigData | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            docker_host = DockerMonitorDockerHost(user_input["docker_host"])
            errors = await self._validate(docker_host)
            if not errors:
                await self.async_set_unique_id(docker_host.unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=docker_host.url,
                    data={"docker_host": docker_host.url},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=build_docker_host_schema(),
            errors=errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: DockerMonitorConfigData | None = None,
    ) -> ConfigFlowResult:
        """Allow editing the Docker host of an existing entry."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        existing = cast("DockerMonitorConfigData", entry.data)

        if user_input is not None:
            docker_host = DockerMonitorDockerHost(user_input["docker_host"])
            errors = await self._validate(docker_host)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={"docker_host": docker_host.url},
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=build_docker_host_schema(existing["docker_host"]),
            errors=errors,
        )

    async def _validate(self, docker_host: DockerMonitorDockerHost) -> dict[str, str]:
        """Test the connection to the Docker daemon."""
        if not docker_host.is_supported:
            return {"base": "invalid_host"}
        client = DockerMonitorApiClient(docker_host_url=docker_host.url)
        try:
            await client.async_connect()
            await client.async_list_container_states()
        except DockerMonitorApiClientCommunicationError as exception:
            LOGGER.error("Failed to connect to Docker: %s", exception)
            return {"base": "connection"}
        except DockerMonitorApiClientError:
            LOGGER.exception("Failed to validate Docker host")
            return {"base": "unknown"}
        finally:
            await client.async_close()
        return {}
