from datetime import timedelta

import pytest
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import device_registry as dr

from custom_components.docker_monitor.const import DOMAIN


async def _open(hass, entry) -> dict:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    return result


def _field(result, name):
    return next(field for field in result["data_schema"].schema if field == name)


@pytest.mark.parametrize(
    ("options", "interval", "suffix"),
    [
        ({}, 15, ""),
        ({"scan_interval": 120.0, "device_name_suffix": "NAS"}, 120, "NAS"),
    ],
)
async def test_the_form_shows_the_current_options(
    hass, config_entry, options, interval, suffix
):
    hass.config_entries.async_update_entry(config_entry, options=options)
    result = await _open(hass, config_entry)
    assert _field(result, "scan_interval").default() == interval
    assert _field(result, "device_name_suffix").description == {
        "suggested_value": suffix
    }


async def _save(hass, entry, options) -> None:
    result = await _open(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input=options
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_the_suffix_renames_the_containers_until_it_is_cleared(
    hass, loaded_entry
):
    def device_name() -> str:
        return (
            dr.async_get(hass)
            .async_get_device_by_identifier(
                (DOMAIN, "prometheus"), loaded_entry.entry_id
            )
            .name
        )

    await _save(hass, loaded_entry, {"scan_interval": 60, "device_name_suffix": "NAS"})
    assert loaded_entry.options == {"scan_interval": 60, "device_name_suffix": "NAS"}
    assert device_name() == "prometheus @ NAS"
    state = hass.states.get("sensor.prometheus_cpu")
    assert state.name == "prometheus @ NAS CPU"

    await _save(hass, loaded_entry, {"scan_interval": 60})
    assert loaded_entry.options == {"scan_interval": 60}
    assert device_name() == "prometheus"


async def test_new_options_set_the_entry_up_once(hass, loaded_entry, daemon):
    await _save(hass, loaded_entry, {"scan_interval": 60.0})
    assert len(daemon.clients) == 2
    assert isinstance(loaded_entry.options["scan_interval"], int)
    coordinator = loaded_entry.runtime_data.coordinator
    assert coordinator.update_interval == timedelta(seconds=60)


async def test_ten_seconds_is_the_shortest_interval(hass, loaded_entry):
    with pytest.raises(InvalidData):
        await _save(hass, loaded_entry, {"scan_interval": 9})
    await _save(hass, loaded_entry, {"scan_interval": 10})
    assert loaded_entry.options == {"scan_interval": 10}
