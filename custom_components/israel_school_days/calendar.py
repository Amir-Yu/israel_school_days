"""Per child: read-only calendar of school vacations (closures + summer)."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import ChildEntity
from .logic import vacations

LOOKAHEAD = timedelta(days=400)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(
        [SchoolVacationsCalendar(hass.data[DOMAIN]["coordinator"], entry, "school_vacations")]
    )


class SchoolVacationsCalendar(ChildEntity, CalendarEntity):
    def _events(self, start: date, end: date) -> list[CalendarEvent]:
        return [
            CalendarEvent(start=s, end=e + timedelta(days=1), summary=self.reason_text(name))
            for s, e, name in vacations(self.coordinator.data or {}, self.calendar_key, start, end)
        ]

    @property
    def event(self) -> CalendarEvent | None:
        """The current vacation, or the next one."""
        today = self.today()
        upcoming = self._events(today, today + LOOKAHEAD)
        return upcoming[0] if upcoming else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        return self._events(start_date.date(), end_date.date())
