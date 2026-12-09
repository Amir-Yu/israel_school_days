"""Day-status decisions, against the real bundled dataset (5787 official, 5788+ predicted)."""

import json
from datetime import date, time
from pathlib import Path

from custom_components.israel_school_days.logic import (
    NO_DATA,
    SUMMER,
    WEEKEND,
    DayStatus,
    day_status,
    vacations,
)

DATASET = json.loads(
    (
        Path(__file__).parent.parent / "custom_components/israel_school_days/data/school-days.json"
    ).read_text(encoding="utf-8")
)


def st(day, **kw):
    args = dict(key="state/elementary", days_per_week=5, observes_fasts=False) | kw
    return day_status(DATASET, day=day, **args)


def test_weekend():
    assert st(date(2026, 12, 4)) == DayStatus(
        "no_school", WEEKEND, None, None
    )  # Friday, 5-day school
    assert st(date(2026, 12, 5)).state == "no_school"  # Shabbat


def test_six_day_friday():
    assert st(date(2026, 11, 6), days_per_week=6).state == "school"


def test_regular_day():
    assert st(date(2026, 11, 8)) == DayStatus("school", None, None, "official")


def test_chanukah():
    s = st(date(2026, 12, 7))
    assert (s.state, s.reason, s.source) == ("no_school", "חנוכה", "official")


def test_isru_chag_is_school():
    assert st(date(2026, 10, 4)).state == "school"


def test_fast_only_if_observed():
    assert st(date(2027, 3, 22)).state == "school"
    assert st(date(2027, 3, 22), observes_fasts=True) == DayStatus(
        "short_day", "תענית אסתר", time(13, 30), "official"
    )


def test_yom_hazikaron_short_for_all():
    s = st(date(2027, 5, 11))
    assert (s.state, s.ends_at) == ("short_day", time(12, 0))


def test_summer():
    assert st(date(2027, 7, 15)).reason == SUMMER
    assert st(date(2027, 7, 15)).state == "no_school"


def test_middle_school_ends_earlier():
    assert st(date(2027, 6, 24), key="state/middle").reason == SUMMER
    assert st(date(2027, 6, 24)).state == "school"  # elementary still in session


def test_before_first_known_year_and_far_future_are_unknown():
    assert st(date(2040, 1, 2)).state == "unknown"
    assert st(date(2040, 1, 2)).reason == NO_DATA


def test_predicted_source():
    assert st(date(2027, 12, 6)).source == "predicted"  # 5788 is predicted in the bundled file


def test_missing_key_is_unknown():
    assert st(date(2026, 11, 8), key="state/nonexistent").state == "unknown"


def test_vacations_overlapping_window_are_not_clipped():
    v = vacations(DATASET, "state/elementary", date(2026, 12, 8), date(2027, 7, 10))
    assert (date(2026, 12, 6), date(2026, 12, 12), "חנוכה") in v  # real start, not the window start
    assert (date(2027, 7, 1), date(2027, 8, 31), SUMMER) in v  # real end
