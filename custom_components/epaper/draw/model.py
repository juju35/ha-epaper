"""What a screen can tell, gathered once for every display. Nothing here depends on Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

SNOW = {"snowy", "snowy-rainy"}
RAIN = {"rainy", "pouring", "lightning", "lightning-rainy", "hail"}
ICONS = {
    "clear-night": "weather-night",
    "cloudy": "weather-cloudy",
    "exceptional": "alert-circle-outline",
    "fog": "weather-fog",
    "hail": "weather-hail",
    "lightning": "weather-lightning",
    "lightning-rainy": "weather-lightning-rainy",
    "partlycloudy": "weather-partly-cloudy",
    "pouring": "weather-pouring",
    "rainy": "weather-rainy",
    "snowy": "weather-snowy",
    "snowy-rainy": "weather-snowy-rainy",
    "sunny": "weather-sunny",
    "windy": "weather-windy",
    "windy-variant": "weather-windy-variant",
}


@dataclass(frozen=True)
class Hour:
    """The forecast of an hour."""

    at: datetime
    condition: str
    temperature: float | None
    rain: float = 0


@dataclass(frozen=True)
class Day:
    """The forecast of a day."""

    on: date
    condition: str
    high: float | None
    low: float | None = None


@dataclass(frozen=True)
class Event:
    """Something in a calendar. `start` is None when it lasts the whole day."""

    on: date
    title: str
    start: datetime | None = None
    ink: str = "b"


@dataclass(frozen=True)
class Bin:
    """A collection."""

    on: date
    name: str
    ink: str = "k"


@dataclass(frozen=True)
class Room:
    """The temperature of a room."""

    name: str
    temperature: str
    humidity: str = ""


@dataclass(frozen=True)
class Thing:
    """The state of something in the house, in words."""

    name: str
    state: str
    icon: str
    ink: str = "k"


@dataclass(frozen=True)
class Alert:
    """What should not stay as it is."""

    kind: str
    name: str
    since: datetime | None = None


@dataclass(frozen=True)
class Model:
    """Everything the screens draw."""

    now: datetime
    night: bool = False
    condition: str = ""
    temperature: float | None = None
    feels: float | None = None
    wind: str = ""
    hours: tuple[Hour, ...] = ()
    days: tuple[Day, ...] = ()
    events: tuple[Event, ...] = ()
    bins: tuple[Bin, ...] = ()
    watched: bool = False  # whether doors, windows or leaks are followed
    rooms: tuple[Room, ...] = ()
    things: tuple[Thing, ...] = ()
    alerts: tuple[Alert, ...] = ()
    sunrise: datetime | None = None
    sunset: datetime | None = None
    masthead: str | None = None  # the name of the paper: None, the usual one; empty, none

    @property
    def today(self) -> date:
        """The day of the screen."""
        return self.now.date()

    @property
    def tomorrow(self) -> date:
        """The day after."""
        return self.today + timedelta(days=1)

    def events_on(self, day: date) -> list[Event]:
        """The events of a day, those of the whole day first; today, those that are over are left out."""
        return [
            event
            for event in self.events
            if event.on == day
            and (event.start is None or day != self.today or event.start >= self.now - timedelta(minutes=30))
        ]

    def bins_on(self, day: date) -> list[Bin]:
        """The collections of a day."""
        return [found for found in self.bins if found.on == day]

    @property
    def bins_out(self) -> list[Bin]:
        """The bins to put out: from noon, those of tomorrow."""
        return self.bins_on(self.tomorrow) if self.now.hour >= 12 else []

    def day(self, on: date) -> Day | None:
        """The forecast of a day."""
        return next((day for day in self.days if day.on == on), None)

    @property
    def snowy(self) -> bool:
        """Whether there is snow outside, now or soon."""
        soon = self.now + timedelta(hours=3)
        return self.condition in SNOW or any(hour.condition in SNOW for hour in self.hours if hour.at <= soon)

    @property
    def rainy(self) -> bool:
        """Whether it rains now."""
        return self.condition in RAIN

    def spell(self) -> tuple[str, datetime] | None:
        """The next change of the sky within 12 hours: snow_until, snow_from, rain_until or rain_from, and when."""
        ahead = [hour for hour in self.hours if hour.at <= self.now + timedelta(hours=12)]
        for kind, group in (("snow", SNOW), ("rain", RAIN)):
            wet = [hour.condition in group for hour in ahead]
            if self.condition in group:
                stop = next(
                    (hour.at for hour, falls in zip(ahead, wet, strict=True) if not falls and hour.at > self.now), None
                )
                if stop:
                    return f"{kind}_until", stop
            elif True in wet:
                return f"{kind}_from", ahead[wet.index(True)].at
        return None
