from datetime import datetime, time

from custom_components.israel_school_days.logic import NO_DATA, DayStatus, Lesson, lessons_for

EVENTS = [
    {
        "start": "2026-11-09T11:30:00+02:00",
        "end": "2026-11-09T12:30:00+02:00",
        "summary": "מתמטיקה",
    },
    {"start": "2026-11-09T08:00:00+02:00", "end": "2026-11-09T08:45:00+02:00", "summary": "אנגלית"},
    {"start": "2026-11-09T12:15:00+02:00", "end": "2026-11-09T13:00:00+02:00", "summary": "ספורט"},
    {"start": "2026-11-09", "end": "2026-11-10", "summary": "להביא בגדי ספורט"},
]
SCHOOL = DayStatus("school", None, None, "official")


def test_school_day_lists_lessons_in_order():
    lessons, notes = lessons_for(EVENTS, SCHOOL)
    assert [x.title for x in lessons] == ["אנגלית", "מתמטיקה", "ספורט"]
    assert lessons[0] == Lesson(
        datetime.fromisoformat("2026-11-09T08:00:00+02:00"),
        datetime.fromisoformat("2026-11-09T08:45:00+02:00"),
        "אנגלית",
    )


def test_no_school_hides_lessons():
    lessons, notes = lessons_for(EVENTS, DayStatus("no_school", "חנוכה", None, "official"))
    assert lessons == [] and notes == ["להביא בגדי ספורט"]


def test_short_day_cut_by_start_time():
    lessons, _ = lessons_for(EVENTS, DayStatus("short_day", "יום הזיכרון", time(12, 0), "official"))
    assert [x.title for x in lessons] == [
        "אנגלית",
        "מתמטיקה",
    ]  # 11:30 starts before 12:00; 12:15 dropped


def test_all_day_event_goes_to_notes():
    lessons, notes = lessons_for(EVENTS, SCHOOL)
    assert notes == ["להביא בגדי ספורט"] and "להביא בגדי ספורט" not in [x.title for x in lessons]


def test_unknown_keeps_everything():
    lessons, _ = lessons_for(EVENTS, DayStatus("unknown", NO_DATA, None, None))
    assert len(lessons) == 3


def test_utc_event_times_are_converted_to_local():
    from zoneinfo import ZoneInfo

    utc = [
        {
            "start": "2026-11-09T10:15:00+00:00",
            "end": "2026-11-09T11:00:00+00:00",
            "summary": "ספורט",
        },
        {"start": "2026-11-09T06:00:00Z", "end": "2026-11-09T06:45:00Z", "summary": "אנגלית"},
    ]
    tz = ZoneInfo("Asia/Jerusalem")
    lessons, _ = lessons_for(utc, DayStatus("short_day", "x", time(12, 0), "official"), tz)
    assert [x.title for x in lessons] == ["אנגלית"]  # 12:15 local is after the 12:00 end
    assert lessons[0].start.hour == 8
