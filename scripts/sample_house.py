"""An invented house for the captures and the tests: neutral names only."""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "custom_components" / "epaper"))

from draw.model import Alert, Bin, Day, Event, Hour, Model, Room, Thing  # noqa: E402

ZONE = timezone(timedelta(hours=1))
NOW = datetime(2027, 1, 12, 14, 5, tzinfo=ZONE)
TODAY = NOW.date()


def _at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2027, 1, 12, hour, minute, tzinfo=ZONE) + timedelta(days=day)


def _on(day: int) -> object:
    return TODAY + timedelta(days=day)


SKIES = [
    "partlycloudy",
    "partlycloudy",
    "cloudy",
    "cloudy",
    "snowy",
    "snowy",
    "snowy",
    "snowy",
    "cloudy",
    "clear-night",
]
HEAT = [4, 4, 3, 2, 1, 1, 0, 0, -1, -1, -2, -2, -3, -3, -3, -3, -2, -2, -1, 0, 1, 1, 2, 2, 1, 1]
RAIN = [0, 0, 0, 0.4, 1.2, 1.8, 2, 1.6, 0.8]

MODEL = Model(
    now=NOW,
    condition="partlycloudy",
    temperature=4,
    feels=1,
    wind="18 km/h",
    hours=tuple(
        Hour(
            _at(0, 14) + timedelta(hours=n),
            SKIES[n] if n < len(SKIES) else "clear-night" if n < 18 else "cloudy",
            heat,
            RAIN[n] if n < len(RAIN) else 0,
        )
        for n, heat in enumerate(HEAT)
    ),
    days=(
        Day(_on(0), "partlycloudy", 5, -2),
        Day(_on(1), "snowy", 1, -3),
        Day(_on(2), "cloudy", 2, -1),
        Day(_on(3), "rainy", 6, 1),
        Day(_on(4), "partlycloudy", 7, 2),
        Day(_on(5), "sunny", 8, 3),
        Day(_on(6), "cloudy", 5, 1),
    ),
    events=(
        Event(_on(0), "Dentist", _at(0, 14, 30), "r"),
        Event(_on(0), "Lunch with Hugo", _at(0, 15, 15), "b"),
        Event(_on(0), "Judo for Lea", _at(0, 17), "g"),
        Event(_on(0), "Neighbourhood council", _at(0, 20, 30), "b"),
        Event(_on(1), "Swimming pool", _at(1, 14), "g"),
        Event(_on(2), "Garage", _at(2, 8), "r"),
        Event(_on(2), "Yoga", _at(2, 18, 30), "b"),
        Event(_on(3), "Cinema", _at(3, 19, 30), "b"),
        Event(_on(4), "Market", _at(4, 10), "g"),
        Event(_on(4), "Snack at Ines", _at(4, 15), "r"),
        Event(_on(5), "Family lunch", _at(5, 12, 30), "b"),
    ),
    bins=(
        Bin(_on(1), "Recycling", "y"),
        Bin(_on(3), "Glass", "g"),
        Bin(_on(7), "Household waste", "k"),
        Bin(_on(9), "Food waste", "r"),
    ),
    rooms=(
        Room("Office", "16.2°", "52 %"),
        Room("Living room", "20.5°", "45 %"),
        Room("Bedroom", "18.0°", "48 %"),
        Room("Bathroom", "21.4°", "61 %"),
    ),
    things=(
        Thing("Front door", "Locked", "lock-outline", "g"),
        Thing("Garage", "Closed", "garage-variant", "g"),
        Thing("Alarm", "Disarmed", "shield-home-outline"),
        Thing("Washing machine", "Off", "washing-machine", "b"),
        Thing("Lights", "On", "lightbulb-on-outline"),
        Thing("Mailbox", "Closed", "mailbox-outline", "g"),
    ),
    sunrise=_at(1, 8, 52),
    sunset=_at(0, 17, 29),
    watched=True,
)
SNOW = replace(MODEL, now=_at(0, 19, 5), condition="snowy", temperature=-1, feels=-5, night=False)
EVENING = replace(MODEL, now=_at(0, 19, 5), night=True, condition="clear-night", temperature=-1)
OPEN = replace(EVENING, condition="snowy", alerts=(Alert("window", "Office window", _at(0, 16, 20)),))
EMPTY = Model(now=NOW)
