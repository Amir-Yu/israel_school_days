"""Pure decision logic: is a given day a school day for a calendar key? No Home Assistant imports."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo
from typing import Literal

# Reasons that are not named by the dataset. They are language-neutral keys here and are
# translated for display (see translations/*.json → state_attributes.reason).
WEEKEND = "weekend"
SUMMER = "summer"
NO_DATA = "no_data"


@dataclass(frozen=True)
class DayStatus:
    state: Literal["school", "short_day", "no_school", "unknown"]
    reason: str | None  # a closure name from the dataset, or one of WEEKEND / SUMMER / NO_DATA
    ends_at: time | None
    source: Literal["official", "predicted"] | None

    @property
    def reason_key(self) -> str | None:
        """WEEKEND / SUMMER / NO_DATA when the reason needs translating, else None."""
        return self.reason if self.reason in (WEEKEND, SUMMER, NO_DATA) else None


def _d(iso: str) -> date:
    return date.fromisoformat(iso)


def _calendars(dataset: dict, key: str) -> list[dict]:
    """The key's calendars for every school year, ordered by year_start."""
    cals = [
        y[key] for y in dataset.get("years", {}).values() if key in y and y[key].get("year_start")
    ]
    return sorted(cals, key=lambda c: c["year_start"])


def _year_end(cal: dict, days_per_week: int) -> date | None:
    ends = cal.get("year_end") or {}
    value = ends.get(str(days_per_week)) or (min(ends.values()) if ends else None)
    return _d(value) if value else None


def day_status(
    dataset: dict, key: str, days_per_week: int, observes_fasts: bool, day: date
) -> DayStatus:
    # Python weekday: Mon=0 … Fri=4, Sat=5
    if day.weekday() == 5 or (day.weekday() == 4 and days_per_week == 5):
        return DayStatus("no_school", WEEKEND, None, None)

    cals = _calendars(dataset, key)
    current = [c for c in cals if _d(c["year_start"]) <= day]
    if not current:
        return DayStatus("unknown", NO_DATA, None, None)
    cal = current[-1]
    source = cal.get("status")

    end = _year_end(cal, days_per_week)
    if end is None:
        return DayStatus("unknown", NO_DATA, None, None)
    if day > end:
        if day <= date(end.year, 8, 31):
            return DayStatus("no_school", SUMMER, None, source)
        return DayStatus("unknown", NO_DATA, None, None)

    for c in cal["closures"]:
        if _d(c["start"]) <= day <= _d(c["end"]):
            return DayStatus("no_school", c["name"], None, source)
    # Explicit school days (Isru Chag, Fast of Esther, …) only mean "not closed": they can still be short.
    iso = day.isoformat()
    for s in cal["short_days"]:
        if s["date"] == iso and (s["condition"] != "fasting_schools" or observes_fasts):
            return DayStatus("short_day", s["reason"], time.fromisoformat(s["ends_at"]), source)
    return DayStatus("school", None, None, source)


def vacations(dataset: dict, key: str, start: date, end: date) -> list[tuple[date, date, str]]:
    """Closures and summer vacations overlapping [start, end], in date order (not clipped).

    The summer vacation's name is the SUMMER key; callers translate it.
    """
    spans: list[tuple[date, date, str]] = []
    cals = _calendars(dataset, key)
    for i, cal in enumerate(cals):
        spans += [(_d(c["start"]), _d(c["end"]), c["name"]) for c in cal["closures"]]
        year_end = _year_end(cal, 5)
        if year_end is not None:
            summer_end = (
                (_d(cals[i + 1]["year_start"]) - timedelta(days=1))
                if i + 1 < len(cals)
                else date(year_end.year, 8, 31)
            )
            spans.append((year_end + timedelta(days=1), summer_end, SUMMER))
    # Real start/end, not clipped to the window: HA filters, and calendar triggers need true starts.
    return sorted((s, e, name) for s, e, name in spans if s <= end and e >= start)


@dataclass(frozen=True)
class Lesson:
    start: datetime
    end: datetime
    title: str


def lessons_for(
    events: list[dict], status: DayStatus, tz: tzinfo | None = None
) -> tuple[list[Lesson], list[str]]:
    """Filter a day's timetable events by its status. All-day events become notes, never lessons.

    Event times are converted to `tz` (HA's local time zone) first: calendar backends may return UTC.
    """

    def local(iso: str) -> datetime:
        value = datetime.fromisoformat(iso)
        return value.astimezone(tz) if tz is not None and value.tzinfo is not None else value

    lessons, notes = [], []
    for e in events:
        title = e.get("summary") or ""
        if "T" not in e["start"]:
            notes.append(title)
            continue
        lessons.append(Lesson(local(e["start"]), local(e["end"]), title))
    if status.state == "no_school":
        return [], notes
    if status.state == "short_day" and status.ends_at is not None:
        lessons = [x for x in lessons if x.start.time() < status.ends_at]
    return sorted(lessons, key=lambda x: x.start), notes
