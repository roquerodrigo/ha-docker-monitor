"""Form schema of the Docker host."""

import probatio
from homeassistant.helpers import selector

from ..const import CONF_DOCKER_HOST, DEFAULT_DOCKER_HOST


def build_docker_host_schema(default_url: str = DEFAULT_DOCKER_HOST) -> probatio.Schema:
    """Return the address form with an address filled in."""
    return probatio.Schema(
        {
            probatio.Required(
                CONF_DOCKER_HOST, default=default_url
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT),
            ),
        },
    )
