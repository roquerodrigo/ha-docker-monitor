"""Options flow for docker_monitor."""

from typing import TYPE_CHECKING, cast

import probatio
from homeassistant.config_entries import ConfigFlowResult, OptionsFlowWithReload
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.helpers import selector

from ..const import (
    CONF_DEVICE_NAME_SUFFIX,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    MIN_SCAN_INTERVAL_SECONDS,
)

if TYPE_CHECKING:
    from ..models import DockerMonitorOptionsData


class DockerMonitorOptionsFlow(OptionsFlowWithReload):
    """Edit the options and reload the entry when they change."""

    async def async_step_init(
        self,
        user_input: DockerMonitorOptionsData | None = None,
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        options = cast("DockerMonitorOptionsData", self.config_entry.options)
        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {
                    probatio.Optional(
                        CONF_SCAN_INTERVAL,
                        default=options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS
                        ),
                    ): probatio.All(
                        selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=MIN_SCAN_INTERVAL_SECONDS,
                                step=5,
                                unit_of_measurement="s",
                                mode=selector.NumberSelectorMode.BOX,
                            ),
                        ),
                        probatio.Coerce(int),
                    ),
                    # A suggested value instead of a default, so clearing the
                    # field removes the suffix rather than restoring it.
                    probatio.Optional(
                        CONF_DEVICE_NAME_SUFFIX,
                        description={
                            "suggested_value": options.get(CONF_DEVICE_NAME_SUFFIX, "")
                        },
                    ): selector.TextSelector(),
                },
            ),
        )
