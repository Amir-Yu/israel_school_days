"""UI setup: one config entry per child."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    CONF_CHILD_NAME,
    CONF_DAYS_PER_WEEK,
    CONF_LEVEL,
    CONF_OBSERVES_FASTS,
    CONF_TIMETABLE,
    CONF_TRACK,
    DOMAIN,
    LEVELS,
    TRACKS,
)


def _select(options, key: str) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=list(options), translation_key=key, mode=SelectSelectorMode.DROPDOWN
        )
    )


def _school_fields(defaults: dict[str, Any]) -> dict:
    return {
        vol.Required(CONF_TRACK, default=defaults.get(CONF_TRACK, "state")): _select(
            TRACKS, CONF_TRACK
        ),
        vol.Required(CONF_LEVEL, default=defaults.get(CONF_LEVEL, "elementary")): _select(
            LEVELS, CONF_LEVEL
        ),
        vol.Required(CONF_DAYS_PER_WEEK, default=defaults.get(CONF_DAYS_PER_WEEK, "5")): _select(
            ("5", "6"), CONF_DAYS_PER_WEEK
        ),
        vol.Required(
            CONF_TIMETABLE, default=defaults.get(CONF_TIMETABLE, vol.UNDEFINED)
        ): EntitySelector(EntitySelectorConfig(domain="calendar")),
        vol.Required(
            CONF_OBSERVES_FASTS, default=defaults.get(CONF_OBSERVES_FASTS, False)
        ): BooleanSelector(),
    }


class IsraelSchoolDaysConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            # The name itself, not slugify(): slugify drops Hebrew letters ("אלי" and "לי" collide).
            await self.async_set_unique_id(user_input[CONF_CHILD_NAME].strip().casefold())
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=user_input[CONF_CHILD_NAME], data=user_input)
        schema = vol.Schema({vol.Required(CONF_CHILD_NAME): TextSelector(), **_school_fields({})})
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return IsraelSchoolDaysOptionsFlow()


class IsraelSchoolDaysOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=vol.Schema(_school_fields(current)))
