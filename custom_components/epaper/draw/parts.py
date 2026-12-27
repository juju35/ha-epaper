"""What the styles share: the sentence of the screen, the hours, the lists."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from .canvas import Canvas
from .model import ICONS, RAIN, SNOW, Bin, Day, Event, Hour, Model
from .words import Words


@dataclass(frozen=True)
class Head:
    """The most important thing of a screen."""

    icon: str
    text: str
    side: str = ""
    ink: str = "k"
    mark: str = "w"


def names(bins: list[Bin]) -> str:
    """The names of some bins."""
    return ", ".join(dict.fromkeys(found.name for found in bins))


def _alert(m: Model, w: Words) -> Head | None:
    if not m.alerts:
        return None
    first = m.alerts[0]
    text = w("leak" if first.kind == "leak" else "is_open", first.name)
    if len(m.alerts) > 1:
        text += f" +{len(m.alerts) - 1}"
    icon = {"leak": "water-alert", "door": "door-open", "garage": "garage-open-variant"}.get(
        first.kind, "window-open-variant"
    )
    return Head(icon, text, w("since", w.time(first.since)) if first.since else "", "r")


def _bins(m: Model, w: Words) -> Head | None:
    if out := m.bins_out:
        return Head(
            "trash-can-outline", w("bins_tonight", names(out)), "", "k", out[0].ink if out[0].ink != "k" else "w"
        )
    return None


def _sky(m: Model, w: Words) -> Head | None:
    if not (spell := m.spell()):
        return None
    kind, at = spell
    return Head("snowflake" if kind.startswith("snow") else "umbrella-outline", w(kind, w.hour(at)), "", "b")


def _event(m: Model, w: Words) -> Head | None:
    for day, when in ((m.today, w("today")), (m.tomorrow, w("tomorrow"))):
        if events := m.events_on(day):
            first = events[0]
            return Head(
                "calendar", first.title, " ".join(filter(None, (when, w.time(first.start) if first.start else "")))
            )
    return None


def head(m: Model, w: Words, screen: str) -> Head:
    """The sentence of a screen: what matters the most comes first."""
    order = {"home": (_alert,), "bins": (_bins,), "weather": (_sky,), "week": (_event,)}.get(
        screen, (_alert, _bins, _sky, _event)
    )
    for look in order:
        if found := look(m, w):
            return found
    if screen == "home":
        return Head("check-circle-outline", w("all_closed"), "", "g") if m.watched else Head("home-outline", w("home"))
    if screen == "bins":
        coming = [item for item in m.bins if item.on >= m.today]
        if coming:
            first = [item for item in coming if item.on == coming[0].on]
            return Head(
                "trash-can-outline",
                names(first),
                w.day_month(first[0].on),
                "k",
                first[0].ink if first[0].ink != "k" else "w",
            )
        return Head("check-circle-outline", w("no_bins"))
    if screen == "weather" and m.condition:
        return Head(ICONS.get(m.condition, "weather-cloudy"), w.condition(m.condition), "", "b")
    if screen == "weather":
        return Head("information-outline", w("nothing_followed"))
    return Head("calendar-blank-outline", w("nothing"))


def coming(m: Model, *, skip_out: bool = True) -> list[Bin]:
    """The collections to come, those of tonight's sentence left out."""
    out = m.bins_out if skip_out else []
    return [item for item in m.bins if item.on >= m.today and item not in out]


def sky_colour(condition: str) -> str:
    """The ink of a weather icon."""
    return "b" if condition in SNOW | RAIN | {"clear-night"} else "k"


def every(m: Model, count: int) -> list:
    """Some hours of the forecast, two hours apart when there are enough."""
    ahead = [hour for hour in m.hours if hour.at > m.now]
    step = 2 if len(ahead) >= count * 2 - 1 else 1
    return ahead[::step][:count]


def spread(m: Model, x: float, room: float, count: int) -> Iterator[tuple[float, Hour]]:
    """Some hours of the forecast, each with its middle in the room."""
    found = every(m, count)
    for number, hour in enumerate(found):
        yield x + room / len(found) * (number + 0.5), hour


def hours(
    c: Canvas, m: Model, w: Words, x: float, y: float, room: float, count: int, size: float, *, ink: str = "k"
) -> None:
    """The next hours, one above the other: hour, sky, temperature."""
    for middle, hour in spread(m, x, room, count):
        sky = sky_colour(hour.condition) if ink == "k" else ink
        c.text(middle, y + size * 0.45, w.hour(hour.at), "cm", max(15, size * 0.46), ink, "ms")
        c.icon(middle, y + size * 1.08, ICONS.get(hour.condition, "weather-cloudy"), size, sky)
        c.text(middle, y + size * 2.12, w.degrees(hour.temperature), "b", max(18, size * 0.56), ink, "ms")


def hours_flat(c: Canvas, m: Model, w: Words, x: float, y: float, room: float, count: int) -> None:
    """The next hours on black: hour above, sky and temperature side by side."""
    for middle, hour in spread(m, x, room, count):
        c.text(middle, y + 24, w.hour(hour.at), "cm", 21, "w", "ms")
        c.icon(middle - 21, y + 62, ICONS.get(hour.condition, "weather-cloudy"), 48, "w")
        c.text(middle + 7, y + 72, w.degrees(hour.temperature), "ck", 28, "y", other="w")


def when(event: Event, w: Words) -> str:
    """The hour of an event; nothing when it lasts the whole day."""
    return w.time(event.start) if event.start else ""


def agenda(
    c: Canvas,
    events: list[Event],
    w: Words,
    x: float,
    y: float,
    room: float,
    *,
    most: int,
    size: float,
    step: float,
    column: float,
    line: bool = False,
) -> None:
    """A list of events: the hour, the ink of the calendar, the title. What does not fit is told by one last line."""
    shown = events[:most]
    for number, event in enumerate(shown):
        base = y + number * step
        c.fit(
            x + column,
            base,
            when(event, w) or "•",
            "cb" if not line else "ck",
            size - 2 if not line else size + 7,
            column,
            anchor="rs",
        )
        c.box(x + column + 10, base - size * 0.82, 7, size, event.ink)
        c.fit(x + column + 28, base, event.title, "m", size, room - column - 28)
        if line:
            c.box(x, base + step * 0.27, room, 2)
        else:
            c.dots(x, base + step - size - 4, x + room)
    if rest := events[most:]:
        more = f"+ {' '.join(filter(None, (when(rest[0], w), rest[0].title)))}"
        if len(rest) > 1:
            more += f" (+{len(rest) - 1})"
        c.fit(x + column + 28, y + most * step - size * 0.2, more, "cm", 20, room - column - 28)


def span(day: Day, w: Words) -> str:
    """The temperatures of a day, without the one the forecast does not give."""
    return " / ".join(w.degrees(value) for value in (day.low, day.high) if value is not None)


def tomorrow_line(m: Model, w: Words) -> list[tuple[str, str]]:
    """What tomorrow holds, as icons and short texts."""
    found = []
    if day := m.day(m.tomorrow):
        found.append((ICONS.get(day.condition, "weather-cloudy"), span(day, w)))
    if bins := m.bins_on(m.tomorrow):
        found.append(("trash-can-outline", names(bins)))
    found += [("calendar", " ".join(filter(None, (when(event, w), event.title)))) for event in m.events_on(m.tomorrow)]
    return found
