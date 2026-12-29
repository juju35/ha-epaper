"""Reads the house: the weather, the calendars, the bins, the rooms and what is open."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_translate_state
from homeassistant.util import dt as dt_util

from .const import (
    AHEAD,
    AHEAD_BINS,
    CONF_BINS,
    CONF_CALENDARS,
    CONF_DELAY,
    CONF_OPENINGS,
    CONF_ROOMS,
    CONF_THINGS,
    CONF_WEATHER,
    DEFAULT_DELAY,
    FORECAST,
    UPDATE,
)
from .draw.model import ICONS, Alert, Bin, Day, Event, Hour, Model, Room, Thing

_LOGGER = logging.getLogger(__name__)

NOTHING = {STATE_UNAVAILABLE, STATE_UNKNOWN}
CALENDAR_INKS = "rbg"
# The ink of a bin, from what it is called. The first that matches wins.
BIN_INKS = (
    (
        "y",
        r"yellow|jaune|gelb|amarill|giall|geel|amarel|żółt|жут|žut|galben|gul\b|жълт|ж[её]лт|жовт|sárga|žlt|rumen|dzelten|κίτριν",
    ),
    ("b", r"blue|bleu|blau|azul|\bblu\b|blauw|niebiesk|плав|plav|albastr|blå|син|kék|modr|moder|zil[aā]|μπλε"),
    (
        "r",
        r"\bred\b|rouge|\brot|roj[ao]|ross[ao]|\brood|vermelh|czerwon|црвен|crven|roș|rød|röd|червен|красн|червон|piros|červen|rdeč|sarkan|κόκκιν",
    ),
    (
        "g",
        r"green|vert\b|verte|grün|verde|groen|zielon|зелен|zelen|grøn|grön|zöld|zaļ|πράσιν|glass?\b|verre|vetro|vidrio|vidro|szkło|sticl|стекл|скло|üveg|sklo|stikl|γυαλ|garden|garten|jardin",
    ),
    ("r", r"\bbio|food|organi|compost|kompost|umido|gft|déchets alim"),
    ("b", r"paper|papier|carta|papel|хартия|бумаг|папір|papír|χαρτ|carton"),
    ("y", r"recycl|recicl|ricicl|emballage|packag|verpack|plasti|пласт|πλαστ|\bpmd\b|wertstoff"),
)
LEAKS = {"moisture"}
DOORS = {"door": "door", "garage_door": "garage"}
THING_ICONS = {
    "lock": ("lock-outline", "lock-open-variant-outline"),
    "alarm_control_panel": ("shield-home-outline", "shield-home-outline"),
    "cover": ("window-shutter", "window-shutter-open"),
    "light": ("lightbulb-outline", "lightbulb-on-outline"),
    "person": ("account-outline", "account-outline"),
    "device_tracker": ("account-outline", "account-outline"),
    "climate": ("thermostat", "thermostat"),
    "vacuum": ("robot-vacuum", "robot-vacuum"),
    "lawn_mower": ("robot-mower-outline", "robot-mower-outline"),
    "media_player": ("television", "television"),
    "fan": ("fan", "fan"),
    "water_heater": ("water-boiler", "water-boiler"),
    "switch": ("power-plug-outline", "power-plug-outline"),
    "input_boolean": ("toggle-switch-off-outline", "toggle-switch-outline"),
}
CLASS_ICONS = {
    "garage": "garage-variant",
    "garage_door": "garage-variant",
    "door": "door-closed",
    "window": "window-closed-variant",
    "battery": "battery-outline",
    "humidity": "water-percent",
    "temperature": "thermometer",
    "power": "flash-outline",
    "energy": "flash-outline",
    "carbon_dioxide": "molecule-co2",
    "smoke": "fire",
}
CALM = {"locked", "closed", "home", "armed_away", "armed_home", "armed_night"}
STRONG = {"unlocked", "open", "triggered", "jammed", "problem"}


def bin_ink(name: str) -> str:
    """The ink of a bin, black when its name tells nothing."""
    low = name.casefold()
    return next((ink for ink, pattern in BIN_INKS if re.search(pattern, low)), "k")


def _number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _quarter(now: datetime) -> datetime:
    return now.replace(minute=now.minute // 15 * 15, second=0, microsecond=0)


class House:
    """What the screens tell, read again every few minutes."""

    def __init__(self, hass: HomeAssistant, settings: Mapping[str, Any]) -> None:
        """Keep what is followed."""
        self.hass = hass
        self.settings = settings
        self._read_at: datetime | None = None
        self._again: timedelta = FORECAST
        # What each entity answered last: a calendar that is away for a moment does not empty the screens.
        self._kept: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self._hours: tuple[Hour, ...] = ()
        self._days: tuple[Day, ...] = ()
        self._events: tuple[Event, ...] = ()
        self._bins: tuple[Bin, ...] = ()
        self._quiet: set[str] = set()

    @property
    def followed(self) -> list[str]:
        """The entities whose changes matter at once."""
        found = [self.settings[CONF_WEATHER]] if self.settings.get(CONF_WEATHER) else []
        for key in (CONF_CALENDARS, CONF_BINS, CONF_ROOMS, CONF_OPENINGS, CONF_THINGS):
            found += self.settings.get(key, [])
        return list(dict.fromkeys(found))

    @property
    def missing(self) -> list[str]:
        """The entities followed that do not answer. Unknown is an answer: that of a sensor with nothing to tell."""
        states = ((entity_id, self.hass.states.get(entity_id)) for entity_id in self.followed)
        return [entity_id for entity_id, state in states if state is None or state.state == STATE_UNAVAILABLE]

    def conditions(self) -> dict[str, str]:
        """The names of the weather conditions, in the language of the house."""
        names = {key: async_translate_state(self.hass, key, "weather", None, None, None) for key in ICONS}
        return {key: name for key, name in names.items() if name and name != key}

    async def async_read(self, *, force: bool = False) -> Model:
        """Everything the screens can tell now."""
        now = dt_util.now()
        if force or self._read_at is None or now - self._read_at >= self._again or now.date() != self._read_at.date():
            self._read_at = now
            self._again = FORECAST
            await self._async_forecasts(now)
            start = dt_util.start_of_local_day(now)
            self._events = tuple(await self._async_events(self.settings.get(CONF_CALENDARS, []), start, start + AHEAD))
            found = await self._async_events(self.settings.get(CONF_BINS, []), start, start + AHEAD_BINS)
            self._bins = tuple(dict.fromkeys(Bin(item.on, item.title, bin_ink(item.title)) for item in found))
        sun = self.hass.states.get("sun.sun")
        weather = self.hass.states.get(self.settings.get(CONF_WEATHER) or "weather.none")
        if weather and weather.state in NOTHING:
            weather = None
        attributes = weather.attributes if weather else {}
        wind = _number(attributes.get("wind_speed"))
        return Model(
            now=_quarter(now),
            night=bool(sun and sun.state == "below_horizon"),
            condition=weather.state if weather else "",
            temperature=self._degrees(attributes.get("temperature")),
            feels=self._degrees(attributes.get("apparent_temperature")),
            wind=f"{round(wind / 5) * 5} {attributes.get('wind_speed_unit', '')}".strip() if wind is not None else "",
            hours=self._hours,
            days=self._days,
            events=self._events,
            bins=self._bins,
            watched=any(self._state(entity) for entity in self.settings.get(CONF_OPENINGS, [])),
            rooms=tuple(self._rooms()),
            things=tuple(self._things()),
            alerts=tuple(self._alerts(now)),
            sunrise=self._sun(sun, "next_rising"),
            sunset=self._sun(sun, "next_setting"),
        )

    def _state(self, entity_id: str) -> State | None:
        state = self.hass.states.get(entity_id)
        return state if state and state.state not in NOTHING else None

    @staticmethod
    def _degrees(value: Any) -> float | None:
        number = _number(value)
        return None if number is None else round(number)

    @staticmethod
    def _sun(state: State | None, key: str) -> datetime | None:
        value = state.attributes.get(key) if state else None
        found = value if isinstance(value, datetime) else dt_util.parse_datetime(str(value)) if value else None
        return dt_util.as_local(found).replace(second=0, microsecond=0) if found else None

    # -- the forecasts and the calendars ------------------------------------------------------------
    async def _async_ask(
        self, domain: str, service: str, entity_id: str, data: dict[str, Any]
    ) -> dict[str, Any] | None:
        """The answer of an action for one entity; None when it fails, told once."""
        try:
            answer = await self.hass.services.async_call(
                domain, service, {"entity_id": entity_id, **data}, blocking=True, return_response=True
            )
        except (HomeAssistantError, ValueError) as err:
            if entity_id not in self._quiet:
                self._quiet.add(entity_id)
                _LOGGER.warning("%s did not answer %s.%s: %s", entity_id, domain, service, type(err).__name__)
            return None
        self._quiet.discard(entity_id)
        found = (answer or {}).get(entity_id)
        return found if isinstance(found, dict) else None

    async def _async_list(
        self, domain: str, service: str, entity_id: str, data: dict[str, Any], name: str, kind: str
    ) -> tuple[list[dict[str, Any]], bool]:
        """The list an entity gives, and whether it is fresh: else the last one known, asked again soon."""
        answer = await self._async_ask(domain, service, entity_id, data) if self._state(entity_id) else None
        if answer is None:
            self._again = UPDATE
            return self._kept.get((entity_id, kind), []), False
        self._kept[entity_id, kind] = found = answer.get(name) or []
        return found, True

    async def _async_forecasts(self, now: datetime) -> None:
        entity_id = self.settings.get(CONF_WEATHER)
        if not entity_id:
            return
        state = self._state(entity_id)
        # Away: both are asked, for what is known of them.
        features = int(state.attributes.get("supported_features", 0)) if state else 3
        # 1: by day, 2: by hour (WeatherEntityFeature).
        if features & 2:
            found, fresh = await self._async_list(
                "weather", "get_forecasts", entity_id, {"type": "hourly"}, "forecast", "hourly"
            )
            self._hours = tuple(
                Hour(
                    dt_util.as_local(at),
                    str(item.get("condition") or ""),
                    self._degrees(item.get("temperature")),
                    round(_number(item.get("precipitation")) or 0, 1),
                )
                for item in found[:48]
                if (at := dt_util.parse_datetime(str(item.get("datetime"))))
                and (fresh or dt_util.as_local(at) > now - timedelta(hours=1))
            )
        if features & 1:
            found, fresh = await self._async_list(
                "weather", "get_forecasts", entity_id, {"type": "daily"}, "forecast", "daily"
            )
            self._days = tuple(
                Day(
                    dt_util.as_local(at).date(),
                    str(item.get("condition") or ""),
                    self._degrees(item.get("temperature")),
                    self._degrees(item.get("templow")),
                )
                for item in found[:10]
                if (at := dt_util.parse_datetime(str(item.get("datetime"))))
                and (fresh or dt_util.as_local(at).date() >= now.date())
            )

    async def _async_events(self, calendars: list[str], start: datetime, end: datetime) -> list[Event]:
        found: list[Event] = []
        span = {"start_date_time": start.isoformat(), "end_date_time": end.isoformat()}
        for number, entity_id in enumerate(calendars):
            items, _ = await self._async_list(
                "calendar", "get_events", entity_id, span, "events", f"events {(end - start).days}"
            )
            for item in items[:300]:
                found += _days_of(item, CALENDAR_INKS[number % len(CALENDAR_INKS)], start.date(), end.date())
        unique = {(event.on, event.start, event.title.casefold()): event for event in reversed(found)}
        return sorted(
            unique.values(), key=lambda event: (event.on, event.start is not None, event.start or start, event.title)
        )

    # -- the house ----------------------------------------------------------------------------------
    def _name(self, state: State) -> str:
        """The name of an entity: that of its room for a temperature, else its own."""
        return str(state.attributes.get("friendly_name") or state.entity_id.split(".")[1].replace("_", " "))

    def _rooms(self) -> list[Room]:
        entities, devices, areas = er.async_get(self.hass), dr.async_get(self.hass), ar.async_get(self.hass)
        comma = self.hass.config.language.split("-")[0] != "en"
        found = []
        for entity_id in self.settings.get(CONF_ROOMS, []):
            state = self._state(entity_id)
            value = _number(state.state) if state else None
            if state is None or value is None:
                continue
            entry = entities.async_get(entity_id)
            device = devices.async_get(entry.device_id) if entry and entry.device_id else None
            area = areas.async_get_area((entry and entry.area_id) or (device and device.area_id) or "")
            text = f"{round(value * 2) / 2:.1f}°"
            humidity = ""
            if device:
                for other in er.async_entries_for_device(entities, device.id):
                    if (other.device_class or other.original_device_class) == "humidity" and (
                        near := self._state(other.entity_id)
                    ):
                        level = _number(near.state)
                        humidity = f"{round(level / 5) * 5} %" if level is not None else ""
                        break
            found.append(
                Room(
                    area.name if area else self._name(state),
                    (text.replace(".", ",") if comma else text).replace("-", "−"),
                    humidity,
                )
            )
        return found

    def _things(self) -> list[Thing]:
        entities = er.async_get(self.hass)
        found = []
        for entity_id in self.settings.get(CONF_THINGS, []):
            if not (state := self._state(entity_id)):
                continue
            entry = entities.async_get(entity_id)
            kind = state.attributes.get("device_class")
            unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
            number = _number(state.state)
            if number is not None:
                text = f"{number:.0f}" if abs(number) >= 100 or number == int(number) else f"{number:.1f}"
                text = f"{text} {unit}" if unit else text
            else:
                text = async_translate_state(
                    self.hass,
                    state.state,
                    state.domain,
                    entry.platform if entry else None,
                    entry.translation_key if entry else None,
                    kind,
                )
            active = state.state in {STATE_ON, "open", "opening", "unlocked"}
            icons = THING_ICONS.get(state.domain, ("information-outline", "eye-outline"))
            icon = CLASS_ICONS.get(str(kind)) or icons[active]
            if (own := str(state.attributes.get("icon") or "")).startswith("mdi:"):
                icon = own.removeprefix("mdi:")
            ink = "g" if state.state in CALM else "r" if state.state in STRONG else "k"
            found.append(Thing(self._name(state), text[:1].upper() + text[1:], icon, ink))
        return found

    def _alerts(self, now: datetime) -> list[Alert]:
        delay = timedelta(minutes=self.settings.get(CONF_DELAY, DEFAULT_DELAY))
        found = []
        for entity_id in self.settings.get(CONF_OPENINGS, []):
            state = self._state(entity_id)
            if not state or state.state != STATE_ON:
                continue
            kind = str(state.attributes.get("device_class"))
            leak = kind in LEAKS
            if leak or now - state.last_changed >= delay:
                since = dt_util.as_local(state.last_changed).replace(second=0, microsecond=0)
                found.append(Alert("leak" if leak else DOORS.get(kind, "window"), self._name(state), since))
        return sorted(found, key=lambda alert: (alert.kind != "leak", alert.since or now))


def _days_of(item: dict[str, Any], ink: str, first: date, last: date) -> list[Event]:
    """An event of a calendar, once for each of its days."""
    title = " ".join(str(item.get("summary") or "").split())[:80]
    begin, finish = str(item.get("start") or ""), str(item.get("end") or "")
    if not title:
        return []
    if "T" not in begin and " " not in begin:
        start, stop = dt_util.parse_date(begin), dt_util.parse_date(finish)
        if not start:
            return []
        stop = max(stop or start, start + timedelta(days=1))
        days = [first + timedelta(days=number) for number in range((last - first).days)]
        return [Event(day, title, None, ink) for day in days if start <= day < stop]
    at = dt_util.parse_datetime(begin)
    if not at:
        return []
    at = dt_util.as_local(at)
    ends = dt_util.parse_datetime(finish)
    ends = dt_util.as_local(ends) if ends else at
    found = [Event(at.date(), title, at, ink)] if first <= at.date() < last else []
    # The days in the middle of a long event are busy from morning to evening.
    day = max(at.date() + timedelta(days=1), first)
    while day < min(ends.date(), last):
        found.append(Event(day, title, None, ink))
        day += timedelta(days=1)
    return found
