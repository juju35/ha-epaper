"""Style « gazette »: the front page of the newspaper of the house."""

from __future__ import annotations

from datetime import timedelta

from .canvas import Canvas
from .model import ICONS, Event, Model
from .parts import coming, every, head, names, sky_colour, span, tomorrow_line, when
from .scenes import landscape
from .words import Words

INKS = "rbg"


def _ear(c: Canvas, x: float, icon: str, top: str, foot: str) -> None:
    """A small box beside the title."""
    c.box(x, 12, 126, 60, None, line="k", thick=2)
    c.box(x + 4, 16, 118, 52, None, line="k", thick=1)
    c.icon(x + 27, 42, icon, 36)
    c.fit(x + 49, 39, top, "cb", 21, 72)
    c.fit(x + 49, 60, foot, "cm", 17, 70, least=0.8)


def _dateline(c: Canvas, m: Model, w: Words, stamp: str, y: float) -> float:
    """The date and the edition, between two lines. Returns where they end."""
    c.box(16, y, c.w - 32, 3)
    c.box(16, y + 25, c.w - 32, 1)
    c.text(18, y + 20, w.sentence(w.full(m.today)), "cm", 17)
    c.text(c.w - 18, y + 20, w("edition", stamp), "cm", 17, anchor="rs")
    return y + 26


def front(c: Canvas, m: Model, w: Words, stamp: str, title: str, sub: str) -> float:
    """The title of the paper, the date, the headline. Returns where the articles begin."""
    large = c.w > 600
    today = m.day(m.today)
    if large and m.temperature is not None:
        _ear(c, 16, ICONS.get(m.condition, "thermometer"), w.degrees(m.temperature), w.condition(m.condition))
        _ear(c, c.w - 142, "weather-night", w.degrees(today.low) if today else "–", w("tonight"))
    name = w("gazette") if m.masthead is None else m.masthead
    if not name:
        return _bare(c, m, w, stamp, title, sub, large)
    # A name of one's own may carry accents on its capitals: lower on the narrow panels, to keep them on the paper.
    most, room = 44 if large or m.masthead is None else 34, c.w - (320 if large else 40)
    c.fit(c.w / 2, 56 if large else 40, name, "sk", most, room, anchor="ms", least=18 / most)
    y = 82.0 if large else 54.0
    y = _dateline(c, m, w, stamp, y)
    size = c.size_for(title, "sk", 54 if large else 40, c.w - 40, 32 if large else 28)
    lines = c.lines(title, "sk", size, c.w - 40, 1 if large else 2)
    for line in lines:
        y += size + (4 if large else 2)
        c.text(c.w / 2, y, line, "sk", size, "r", "ms")
    y += size * 0.27
    if sub:
        y += 20
        c.fit(c.w / 2, y, sub, "m", 20, c.w - 40, anchor="ms")
    return y + 12


def _bare(c: Canvas, m: Model, w: Words, stamp: str, title: str, sub: str, large: bool) -> float:
    """Without the name of the paper: the headline takes its place, the date under it."""
    room = c.w - (320 if large else 40)
    size = c.size_for(title, "sk", 54 if large else 40, room, 26)
    lines = c.lines(title, "sk", size, room, 2)
    y = (58 if len(lines) == 1 else 36) if large else 40
    for number, line in enumerate(lines):
        c.text(c.w / 2, y + number * (size + 2), line, "sk", size, "r", "ms")
    y = 82.0 if large else y + (len(lines) - 1) * (size + 2) + 14
    y = _dateline(c, m, w, stamp, y)
    if sub:
        y += 24
        c.fit(c.w / 2, y, sub, "m", 20, c.w - 40, anchor="ms")
    return y + 12


def engraving(c: Canvas, m: Model, w: Words, x: float, y: float, wide: float, height: float) -> None:
    """The house, framed, with its caption."""
    height = min(height, wide * 0.455)  # lower, so that the bins at the gate stay in the picture
    landscape(c, m, x, y, wide, height)
    c.box(x, y, wide, height, None, line="k", thick=2)
    c.box(x - 4, y - 4, wide + 8, height + 8, None, line="k", thick=1)
    c.fit(
        x + wide / 2,
        y + height + 22,
        ", ".join(filter(None, (w("home"), w.condition(m.condition).lower()))),
        "cm",
        17,
        wide,
        anchor="ms",
    )


def _column(c: Canvas, x: float, y: float, text: str, wide: float) -> None:
    c.box(x, y, wide, 26)
    c.fit(x + wide / 2, y + 20, text, "sb", 19, wide - 10, "w", "ms")


def _events(
    c: Canvas, events: list[Event], w: Words, x: float, y: float, wide: float, *, most: int, step: float = 48
) -> None:
    if not events:
        for number, line in enumerate(c.lines(w("nothing"), "r", 19, wide, 3)):
            c.text(x, y + number * 22, line, "r", 19)
        return
    for number, event in enumerate(events[:most]):
        hour = when(event, w) or "•"
        if number == most - 1 and len(events) > most:
            hour += f"  (+{len(events) - most})"
        c.fit(x, y + number * step, hour, "cb", 21, wide, INKS[number % 3])
        c.fit(x, y + number * step + 22, event.title, "m", 20, wide)


def _hours(c: Canvas, m: Model, w: Words, x: float, y: float, wide: float, count: int, size: float = 34) -> None:
    found = every(m, count)
    for number, hour in enumerate(found):
        step = wide / len(found)
        middle = x + step * (number + 0.5)
        c.fit(middle, y + 14, w.hour(hour.at), "cm", 17, step - 3, anchor="ms")
        c.icon(middle, y + 18 + size / 2, ICONS.get(hour.condition, "weather-cloudy"), size, sky_colour(hour.condition))
        c.text(middle, y + size + 38, w.degrees(hour.temperature), "cb", max(19, size * 0.55), anchor="ms")


def _strip(c: Canvas, items: list[tuple[str, str, str, str]], y: float) -> None:
    """The bottom of the page: an icon, a title, a line."""
    c.box(16, y - 4, c.w - 32, 2)
    c.box(16, y, c.w - 32, 1)
    if not items:
        return
    wide = (c.w - 32) / len(items)
    for number, (icon, title, text, ink) in enumerate(items):
        x = 20 + number * wide
        c.icon(x + 18, y + 36, icon, 42, ink)
        c.fit(x + 46, y + 31, title, "sb", 20, wide - 56)
        c.fit(x + 46, y + 55, text, "m", 18, wide - 56)
        if number:
            c.dots(x - 10, y + 6, y + 66, down=True)


def _bottom(c: Canvas, m: Model, w: Words, items: list[tuple[str, str, str, str]], *, days: bool = True) -> float:
    """The strips at the foot of the page: a second one on the taller panels. Returns where the articles end."""
    foot = c.h - 76
    _strip(c, items, foot + 2)
    if c.h < 560:
        return foot
    second = [
        (icon, w("tomorrow").capitalize(), text, INKS[2 - number])
        for number, (icon, text) in enumerate(tomorrow_line(m, w)[:3])
    ]
    if days:
        second = _days(m, w)
    c.box(0, foot - 84, c.w, 78, "w")
    _strip(c, second, foot - 78)
    return foot - 80


def _days(m: Model, w: Words) -> list[tuple[str, str, str, str]]:
    return [
        (
            ICONS.get(item.condition, "weather-cloudy"),
            w.weekday(item.on).capitalize(),
            span(item, w),
            sky_colour(item.condition),
        )
        for item in m.days
        if item.on > m.today
    ][:4]


def _sub(m: Model, w: Words) -> str:
    """The line under the headline: the sky, now and tomorrow."""
    parts = []
    if m.condition:
        parts.append(f"{w.condition(m.condition)}, {w.degrees(m.temperature)}")
    if day := m.day(m.tomorrow):
        parts.append(w.pair(w("tomorrow"), f"{w.condition(day.condition).lower()}, {w.degrees(day.high)}"))
    return ". ".join(parts)


def day(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The day."""
    first = head(m, w, "day")
    y = front(c, m, w, stamp, first.text, " · ".join(filter(None, (first.side, _sub(m, w)))))
    items = [
        (icon, w("tomorrow").capitalize(), text, INKS[2 - number])
        for number, (icon, text) in enumerate(tomorrow_line(m, w)[:3])
    ]
    room = _bottom(c, m, w, items) - y
    engraving(c, m, w, 222, y + 4, 356, room - 36)
    _column(c, 16, y, w("today").capitalize(), 188)
    most = max(2, int((room - 30) // 47))
    _events(c, m.events_on(m.today), w, 16, y + 48, 188, most=most, step=min(56, (room - 30) / most))
    _column(c, 596, y, w("weather"), 188)
    today = m.day(m.today)
    if m.condition:
        c.icon(624, y + 58, ICONS.get(m.condition, "weather-cloudy"), 52)
        c.text(656, y + 74, w.degrees(m.temperature), "sk", 42)
    if today:
        c.fit(784, y + 58, w("high", w.degrees(today.high)), "cm", 17, 66, anchor="rs")
        c.fit(784, y + 78, w("low", w.degrees(today.low)), "cm", 17, 66, anchor="rs")
    _hours(c, m, w, 596, y + 90 + (room - 192) * 0.4, 188, 4)


def weather(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The weather."""
    first = head(m, w, "weather")
    y = front(c, m, w, stamp, first.text, _sub(m, w))
    room = _bottom(c, m, w, _days(m, w), days=False) - y
    engraving(c, m, w, 20, y + 4, 330, room - 36)
    _column(c, 378, y, w("hours"), 406)
    _hours(c, m, w, 378, y + 32, 406, 5, 50)
    line = [w("feels", w.degrees(m.feels))] if m.feels is not None else []
    line += [w("wind", m.wind)] if m.wind else []
    if m.sunrise and m.sunset:
        line.append(f"{w.time(m.sunrise)} – {w.time(m.sunset)}")
    for number, text in enumerate(c.lines(" · ".join(line), "r", 20, 406, 2)):
        c.text(378, y + 152 + number * 24, text, "r", 20)


def bins(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The bins."""
    first = head(m, w, "bins")
    out = m.bins_out
    y = front(c, m, w, stamp, first.text, w("collection", w.full(out[0].on)) if out else first.side)
    engraving(c, m, w, 20, y + 4, 430, c.h - y - 40)
    _column(c, 478, y, w("next_bins"), 306)
    rest = coming(m)
    fits = int((c.h - y - 34) // 58)
    for number, item in enumerate(rest[:fits]):
        top = y + 38 + number * 58
        c.box(478, top, 50, 46, item.ink, radius=4)
        c.text(503, top + 35, str(item.on.day), "sk", 32, c.on(item.ink) if c.has(item.ink) else "w", "ms")
        c.fit(542, top + 20, item.name, "sb", 22, 240)
        c.fit(542, top + 42, w.full(item.on), "m", 18, 240)
        c.dots(478, top + 52, 784)
    if not rest:
        c.fit(478, y + 60, w("no_bins"), "r", 20, 306)


def home(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The house."""
    first = head(m, w, "home")
    y = front(c, m, w, stamp, first.text, first.side.capitalize() if first.side else _sub(m, w))
    room = c.h - 76 - (80 if c.h >= 560 else 0) - y
    fits = int((room - 30) // 46)
    alerts = {alert.name for alert in m.alerts}
    things = [thing for thing in m.things if thing.name not in alerts]
    _bottom(
        c,
        m,
        w,
        [(thing.icon, thing.name, thing.state, thing.ink) for thing in things[fits : fits + 3]]
        or [(icon, w("tomorrow").capitalize(), text, "b") for icon, text in tomorrow_line(m, w)[:3]],
    )
    engraving(c, m, w, 20, y + 4, 340, room - 36)
    _column(c, 386, y, w("rooms"), 190)
    for number, item in enumerate(m.rooms[: int((room - 24) // 36)]):
        base = y + 56 + number * 36
        used = c.text(576, base, item.temperature, "ck", 26, anchor="rs")
        c.fit(386, base, item.name, "m", 22, 182 - used)
        c.dots(386, base + 9, 576)
    _column(c, 596, y, w("brief"), 188)
    for number, thing in enumerate(things[:fits]):
        c.fit(596, y + 48 + number * 46, thing.name, "m", 20, 188)
        c.fit(596, y + 69 + number * 46, thing.state, "cb", 20, 188, thing.ink)


def week(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The week."""
    first = head(m, w, "week")
    y = front(c, m, w, stamp, first.text, " · ".join(filter(None, (first.side, _sub(m, w)))))
    wide, gap = 145, 11
    for number in range(5):
        on = m.today + timedelta(days=number)
        x = 16 + number * (wide + gap)
        _column(c, x, y, f"{w.weekday(on).capitalize()} {on.day}", wide)
        found, collected = m.day(on), m.bins_on(on)
        low = c.h - 16 - (48 if found else 0) - (26 if collected else 0)
        _events(c, m.events_on(on), w, x + 2, y + 48, wide - 2, most=max(1, int((low - y - 28) // 46)), step=46)
        if collected:
            c.icon(x + 12, c.h - 74 if found else c.h - 26, "trash-can", 26, collected[0].ink)
            c.fit(x + 30, c.h - 66 if found else c.h - 18, names(collected), "cb", 20, wide - 30)
        if found:
            c.icon(
                x + wide / 2 - 22,
                c.h - 32,
                ICONS.get(found.condition, "weather-cloudy"),
                48,
                sky_colour(found.condition),
            )
            c.text(x + wide / 2 + 10, c.h - 22, w.degrees(found.high), "ck", 28)
        if number:
            c.dots(x - gap / 2, y, c.h - 12, down=True)


SCREENS = {"day": day, "weather": weather, "bins": bins, "home": home, "week": week}
