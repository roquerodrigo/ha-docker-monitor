"""Config flow for docker_monitor."""

from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.core import callback

from .api import (
    DockerMonitorApiClient,
    DockerMonitorApiClientCommunicationError,
    DockerMonitorApiClientError,
    DockerMonitorApiClientResponseError,
)
from .connection import DockerMonitorDockerHost
from .const import CONF_DOCKER_HOST, DEFAULT_DOCKER_HOST, DOMAIN, LOGGER
from .flows import DockerMonitorOptionsFlow, build_docker_host_schema

if TYPE_CHECKING:
    from .models import DockerMonitorConfigData, DockerMonitorConfigEntry


class DockerMonitorFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow for Docker Monitor."""

    VERSION = 2
    MINOR_VERSION = 2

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
        """Add a Docker host."""
        errors: dict[str, str] = {}
        if user_input is not None:
            docker_host = DockerMonitorDockerHost(user_input["docker_host"])
            self._async_abort_entries_match({CONF_DOCKER_HOST: docker_host.url})
            errors = await self._async_validate(docker_host)
            if not errors:
                await self.async_set_unique_id(docker_host.unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=docker_host.url,
                    data={CONF_DOCKER_HOST: docker_host.url},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=build_docker_host_schema(
                user_input["docker_host"] if user_input else DEFAULT_DOCKER_HOST
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: DockerMonitorConfigData | None = None,
    ) -> ConfigFlowResult:
        """
        Change the address of a Docker host.

        The address is the only identity there is: Docker has an id of its own,
        but a read-only proxy refuses the request that returns it. So the unique
        id moves with the address, unless another entry has the new one.
        """
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        config = cast("DockerMonitorConfigData", entry.data)
        if user_input is not None:
            docker_host = DockerMonitorDockerHost(user_input["docker_host"])
            self._async_abort_entries_match({CONF_DOCKER_HOST: docker_host.url})
            errors = await self._async_validate(docker_host)
            if not errors:
                await self.async_set_unique_id(docker_host.unique_id)
                if docker_host.unique_id != entry.unique_id:
                    self._abort_if_unique_id_configured()
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=docker_host.unique_id,
                    title=docker_host.url
                    if entry.title == config["docker_host"]
                    else entry.title,
                    data_updates={CONF_DOCKER_HOST: docker_host.url},
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=build_docker_host_schema(
                (user_input or config)["docker_host"],
            ),
            errors=errors,
        )

    async def _async_validate(
        self, docker_host: DockerMonitorDockerHost
    ) -> dict[str, str]:
        """Test the address and return the form errors, empty on success."""
        if not docker_host.is_supported:
            return {"base": "invalid_host"}
        try:
            client = DockerMonitorApiClient(docker_host.url)
            try:
                await client.async_list_container_states()
            finally:
                await client.async_close()
        except DockerMonitorApiClientCommunicationError as exception:
            LOGGER.debug("Docker unreachable: %s", exception)
            return {"base": "connection"}
        except DockerMonitorApiClientResponseError as exception:
            LOGGER.debug("Docker refused the request: %s", exception)
            return {"base": "refused"}
        except DockerMonitorApiClientError:
            LOGGER.exception("Failed to validate the Docker host")
            return {"base": "unknown"}
        return {}
