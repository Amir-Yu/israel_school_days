from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType

from custom_components.israel_school_days.const import DOMAIN

INPUT = {
    "child_name": "Noa",
    "track": "state",
    "level": "elementary",
    "days_per_week": "5",
    "timetable_calendar": "calendar.noa_timetable",
    "observes_fasts": False,
}


async def _start(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_flow_creates_entry(hass):
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Noa" and result["data"] == INPUT


async def test_flow_duplicate_child_aborts(hass):
    first = await _start(hass)
    await hass.config_entries.flow.async_configure(first["flow_id"], INPUT)
    second = await _start(hass)
    result = await hass.config_entries.flow.async_configure(second["flow_id"], INPUT)
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_hebrew_names_that_slugify_alike_are_distinct(hass):
    for name in ("אלי", "לי"):
        flow = await _start(hass)
        result = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {**INPUT, "child_name": name}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
