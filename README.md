# Israel School Days: Home Assistant integration

[![Tests](https://github.com/Amir-Yu/israel_school_days/actions/workflows/test.yml/badge.svg)](https://github.com/Amir-Yu/israel_school_days/actions/workflows/test.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)

Answers two questions every evening, per child:

1. **Is there school tomorrow?** School / short day / no school, and why (e.g. "חנוכה", "חופשת הקיץ").
2. **What's tomorrow like?** The child's lessons, from their own HA timetable calendar: hidden on days off, and cut off at the early end on short days.

Vacations come from the official Ministry of Education circulars, published as open data by [israel-school-days-data](https://github.com/Amir-Yu/israel-school-days-data). Each answer says whether it is `official` or `predicted` (predicted means the Ministry hasn't published that year yet).

> **Limitations.** Only what the official circular says. Strikes, a school's own days off, and emergency (Home Front Command) closures are unknown to this integration. Arab and Druze tracks are not supported yet.

## Install

[![Open your Home Assistant instance and open this repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Amir-Yu&repository=israel_school_days&category=integration)

Click the button (it asks for your HA address the first time), then *Download* in HACS and restart HA. HACS must already be installed.

Manually: HACS → ⋮ → *Custom repositories* → `https://github.com/Amir-Yu/israel_school_days` (type *Integration*) → install → restart HA.

Then add the integration in one click:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=israel_school_days)

## Set up (one per child)

*Settings → Devices & services → Add integration → Israel School Days*

| Field | Meaning |
|---|---|
| Child's name | Used for the device and the entity ids |
| School system | State / state-religious (ממלכתי / ממ"ד), or recognized non-official (מוכר שאינו רשמי) |
| School level | Kindergarten, elementary, middle, or high school |
| School days per week | 5 (Sun–Thu) or 6 (Sun–Fri) |
| Timetable calendar | Any HA calendar (e.g. Local Calendar or Google) with the weekly lessons as recurring events. All-day events (e.g. "bring PE clothes") show up as `notes`. |
| Ends early on fast days | Per the circular, only schools where teachers and students fast end at 13:30 |

## Entities (for a child named Noa)

| Entity | State | Attributes |
|---|---|---|
| `sensor.noa_school_today` | `school` / `short_day` / `no_school` / `unknown` | `reason`, `reason_key`, `ends_at`, `source`, `track`, `level` |
| `sensor.noa_school_tomorrow` | same | same |
| `sensor.noa_tomorrow_schedule` | number of lessons | `lessons` (`start`, `end`, `title`), `first_start`, `last_end`, `notes`, `status` |
| `calendar.noa_school_vacations` | on during a vacation | vacations and summer, for HA's calendar view |

`reason` is the Ministry's name for the closure (Hebrew, e.g. `חנוכה`). For days the Ministry doesn't name (weekend, summer vacation, no data) it is translated to your Home Assistant language, and `reason_key` holds the stable value (`weekend`, `summer`, `no_data`) for use in automations. `reason_key` is empty for closures named by the Ministry.

The vacation data is downloaded daily; the integration also ships a built-in copy, so it works offline.

## Languages

The UI is available in English and Hebrew (`custom_components/israel_school_days/translations/`). To add a language, copy `en.json`, translate the values and open a pull request. Vacation names come from the Ministry's circulars and are always in Hebrew.

## Example: read tomorrow's schedule at 20:00 on school nights

```yaml
automation:
  - alias: "Noa – tomorrow's schedule"
    triggers:
      - trigger: time
        at: "20:00:00"
    conditions:
      - condition: not
        conditions:
          - condition: state
            entity_id: sensor.noa_school_tomorrow
            state: "no_school"
    actions:
      - action: tts.speak
        target:
          entity_id: tts.google_translate_he_il
        data:
          media_player_entity_id: media_player.kids_room
          message: >
            {% set s = state_attr('sensor.noa_tomorrow_schedule', 'lessons') or [] %}
            {% if is_state('sensor.noa_school_tomorrow', 'short_day') %}
              מחר יום קצר, הלימודים מסתיימים ב-{{ state_attr('sensor.noa_school_tomorrow', 'ends_at') }}.
            {% endif %}
            מחר יש {{ s | count }} שיעורים, הראשון ב-{{ state_attr('sensor.noa_tomorrow_schedule', 'first_start') }}:
            {{ s | map(attribute='title') | join(', ') }}.
            {% set notes = state_attr('sensor.noa_tomorrow_schedule', 'notes') or [] %}
            {% if notes %}לא לשכוח: {{ notes | join(', ') }}.{% endif %}
```

And to skip the morning alarm when there's no school, use a condition on `sensor.noa_school_today` being `no_school`.

## Development

Requires Python 3.13 (what current Home Assistant runs on).

```sh
uv venv -p 3.13 .venv && uv pip install -p .venv/bin/python -r requirements_test.txt
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

The decision logic lives in `custom_components/israel_school_days/logic.py` and has no Home Assistant imports. User-facing text lives in `translations/`, not in code.

`custom_components/israel_school_days/data/school-days.json` is the offline fallback, a copy of `dist/school-days.json` from [israel-school-days-data](https://github.com/Amir-Yu/israel-school-days-data). Refresh it when releasing. Some tests read it, so they follow its contents.

## License

[MIT](LICENSE). Not affiliated with the Israeli Ministry of Education.
