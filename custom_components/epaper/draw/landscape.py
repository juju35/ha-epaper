"""Style « landscape »: the house under today's sky, one sentence, then the details."""

from __future__ import annotations

from datetime import timedelta

from .canvas import Canvas
from .model import ICONS, Model
from .parts import Head, agenda, coming, head, hours, names, sky_colour, tomorrow_line
from .scenes import landscape, sky_ink
from .words import Words


def banner(c: Canvas, y: float, h: Head, *, height: float = 54, size: float = 30) -> None:
    """The sentence, on a strip."""
    c.box(0, y, c.w, height, h.ink)
    ink = c.on(h.ink)
    c.icon(38, y + height / 2, h.icon, height * 0.7, h.mark if h.ink == "k" else ink, "w")
    side = c.text(c.w - 22, y + height / 2 + 8, h.side, "cm", 23, ink, "rs") if h.side else 0
    c.fit(68, y + height / 2 + size * 0.35, h.text, "b", size, c.w - 96 - side, ink)


def _title(c: Canvas, m: Model, small: str, large: str, *, room: float = 250) -> None:
    ink = "w" if sky_ink(c, m.night) != "w" else "k"
    c.fit(22, 38, small, "cm", 32, room, ink)
    c.fit(20, 90, large, "ck", 54, room, ink, least=0.6)


def _stamp(c: Canvas, w: Words, stamp: str, y: float, ink: str = "k") -> None:
    c.text(c.w - 20, y, w("updated", stamp) if c.k >= 1 and ink == "k" else stamp, "cm", 16, ink, "rs")


def day(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The day."""
    extra = c.h - 480
    top = 210 + extra * 0.35
    landscape(c, m, 0, 0, c.w, top, scene=210)
    _title(c, m, w.weekday(m.today), w.day_month(m.today))
    banner(c, top, head(m, w, "day"))
    y = top + 94 + extra * 0.12
    events = m.events_on(m.today)
    sky = m.temperature is not None or bool(m.hours)
    room = 416 if sky else c.w - 44
    if events:
        agenda(c, events, w, 22, y, room, most=3 + int(extra > 80), size=27, step=44, column=82)
    else:
        c.icon(48, y + 40, "calendar-blank-outline", 52)
        c.fit(86, y + 50, w("nothing"), "m", 27, room - 70)
    if sky:
        c.dots(456, top + 66, c.h - 56, down=True)
        c.icon(512, y + 12, ICONS.get(m.condition, "thermometer"), 84)
        end = 562 + c.text(562, y + 36, w.degrees(m.temperature), "ck", 76) + 12
        today = m.day(m.today)
        if today:
            c.fit(end, y + 8, w("high", w.degrees(today.high)), "cm", 22, c.w - end - 12)
            c.fit(end, y + 34, w("low", w.degrees(today.low)), "cm", 22, c.w - end - 12)
        hours(c, m, w, 472, y + 50 + extra * 0.25, 308, 5, 32 + extra * 0.08)
    _foot(c, m, w, stamp)


def _foot(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    c.box(0, c.h - 40, c.w, 40)
    y = c.h - 12
    x = 22 + c.text(22, y, w("tomorrow").capitalize(), "cb", 23, "y", other="w") + 20
    end = c.w - 24 - c.text(c.w - 14, y - 1, stamp, "cm", 16, "w", "rs")
    for icon, text in tomorrow_line(m, w) or [("calendar-blank-outline", w("nothing"))]:
        if end - x < 110:
            break
        c.icon(x + 13, y - 8, icon, 26, "w")
        x += 52 + c.text(x + 32, y - 1, c.shorten(text, "m", 20, min(250, end - x - 40)), "m", 20, "w")


def weather(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The weather."""
    extra = c.h - 480
    top = 210 + extra * 0.35
    landscape(c, m, 0, 0, c.w, top, scene=210)
    ink = "w" if sky_ink(c, m.night) != "w" else "k"
    if m.temperature is None:
        _title(c, m, w.weekday(m.today), w.day_month(m.today))
    x = 18 + c.text(18, 84, w.degrees(m.temperature) if m.temperature is not None else "", "ck", 88, ink) + 14
    lines = ([w("feels", w.degrees(m.feels))] if m.feels is not None else []) + ([w("wind", m.wind)] if m.wind else [])
    for number, line in enumerate(lines):
        c.fit(x, 48 + 28 * number, line, "cm", 22, 290 - x, ink)
    banner(c, top, head(m, w, "weather"))
    curve(c, m, w, 62, top + 86, 420, c.h - top - 86 - 40)
    c.dots(512, top + 70, c.h - 16, down=True)
    days = [found for found in m.days if found.on > m.today][:4]
    step = (c.h - top - 110) / 4
    for number, found in enumerate(days):
        y = top + 96 + number * step
        c.fit(530, y, w.short(found.on), "m", 24, 56)
        c.icon(610, y - 8, ICONS.get(found.condition, "weather-cloudy"), 38, sky_colour(found.condition))
        c.text(700, y, w.degrees(found.low), "cm", 24, anchor="rs")
        c.text(778, y, w.degrees(found.high), "ck", 28, anchor="rs")
    if m.sunrise and m.sunset:
        for x, icon, at in ((544, "weather-sunset-up", m.sunrise), (636, "weather-sunset-down", m.sunset)):
            c.icon(x, c.h - 24, icon, 26)
            c.fit(x + 18, c.h - 17, w.time(at), "cm", 19, 62)
    c.text(780, c.h - 17, stamp, "cm", 16, anchor="rs")


def curve(c: Canvas, m: Model, w: Words, x: float, y: float, room: float, height: float) -> None:
    """The temperature as a line and the rain as bars."""
    found = [hour for hour in m.hours if hour.at > m.now and hour.temperature is not None][:24]
    if len(found) < 2:
        c.icon(
            x + room / 2,
            y + height / 2,
            ICONS.get(m.condition, "weather-cloudy"),
            min(150, height),
            sky_colour(m.condition),
        )
        return
    values = [hour.temperature for hour in found]
    low, high = min(values), max(values)
    middle = (low + high) / 2
    span = max(4, high - low)
    base = y + height
    foot = 62
    place = [x + index * room / (len(found) - 1) for index in range(len(found))]

    def level(value: float) -> float:
        return y + (height - foot) * (0.5 - (value - middle) / span) if span else y

    for mark in dict.fromkeys((round(low), round(middle), round(high))):
        c.text(x - 20, level(mark) + 6, w.degrees(mark), "cm", 18, anchor="rs")
        c.dots(x - 12, level(mark), x + room + 12)
    most = max(4, *(hour.rain for hour in found))
    wide = room / (len(found) - 1)
    for left, hour in zip(place, found, strict=True):
        if hour.rain > 0:
            tall = max(3, hour.rain / most * (foot - 14))
            c.box(left - wide * 0.38, base - tall, wide * 0.76, tall, "b")
    c.box(x - 14, base, room + 28, 2)
    c.path([(left, level(value)) for left, value in zip(place, values, strict=True)], "r", 5)
    top = values.index(high)
    c.disc(place[top], level(high), 7, "r")
    if any(hour.rain for hour in found):
        c.text(x - 20, base - 2, "mm", "cm", 16, anchor="rs")
    for index in range(0, len(found), max(1, round((len(found) - 1) / 4))):
        c.text(place[index], base + 24, w.hour(found[index].at), "cm", 18, anchor="ms")


def bins(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The bins."""
    extra = c.h - 480
    top = 210 + extra * 0.35
    landscape(c, m, 0, 0, c.w, top, scene=210)
    out = m.bins_out
    rest = coming(m)
    if out:
        _title(c, m, w("put_out"), w("tonight"))
        first, when = out, w("collection", w.full(out[0].on))
    else:
        _title(c, m, w.weekday(m.today), w.day_month(m.today))
        first = [item for item in rest if item.on == rest[0].on] if rest else []
        rest = rest[len(first) :]
        when = w("collection", w.full(first[0].on)) if first else ""
    ground = first[0].ink if first and first[0].ink != "k" and c.has(first[0].ink) else "w"
    ink = c.on(ground)
    c.box(0, top, c.w, 130, ground)
    c.box(0, top, c.w, 3)
    c.box(0, top + 127, c.w, 3)
    c.icon(76, top + 64, "trash-can" if first else "check-circle-outline", 112, ink)
    c.fit(142, top + 70, names(first) or w("no_bins"), "ck", 68, c.w - 164, ink, least=0.45)
    c.fit(144, top + 110, when, "m", 26, c.w - 166, ink)
    for number, item in enumerate(rest[:3]):
        x = 22 + number * 258
        y = top + 148 + extra * 0.3
        c.box(x, y, 240, 84, None, radius=8, line="k")
        c.box(x + 10, y + 12, 58, 60, item.ink, radius=6)
        c.icon(x + 39, y + 42, "trash-can", 42, c.on(item.ink) if c.has(item.ink) else "w")
        c.fit(x + 80, y + 36, item.name, "b", 25, 152)
        c.fit(x + 80, y + 66, f"{w.short(item.on)} {w.day_month_short(item.on)}", "cm", 21, 152)
    _stamp(c, w, stamp, c.h - 13)


def home(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The house."""
    extra = c.h - 480
    top = 210 + extra * 0.35
    landscape(c, m, 0, 0, c.w, top, scene=210)
    _title(c, m, w("home"), stamp)
    banner(c, top, head(m, w, "home"))
    y = top + 70 + extra * 0.2
    rooms = m.rooms[:4]
    alerts = {alert.name for alert in m.alerts}
    for number, room in enumerate(rooms):
        wide = (c.w - 44 - 12 * (len(rooms) - 1)) / len(rooms)
        x = 22 + number * (wide + 12)
        c.box(x, y, wide, 96, None, radius=8, line="k")
        c.fit(x + 16, y + 34, room.name, "m", 23, wide - 28)
        c.text(x + 14, y + 83, room.temperature, "ck", 46)
        c.text(x + wide - 14, y + 81, room.humidity, "cm", 19, anchor="rs")
    y += (132 if rooms else 40) + extra * 0.12
    things = [thing for thing in m.things if thing.name not in alerts][: 6 if rooms else 12]
    for number, thing in enumerate(things):
        x = 22 + number % 3 * 256
        base = y + number // 3 * 40
        c.icon(x + 15, base - 8, thing.icon, 32, thing.ink)
        used = c.text(x + 240, base, c.shorten(thing.state, "cb", 21, 118), "cb", 21, anchor="rs")
        c.fit(x + 40, base, thing.name, "m", 22, 194 - used)
    if not rooms and not things:
        c.fit(22, y + 20, w("nothing_followed"), "m", 24, c.w - 44)


def week(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The week."""
    extra = c.h - 480
    top = 114 + extra * 0.3
    landscape(c, m, 0, 0, c.w, top, wide=True, bins=False, scene=114)
    ink = "w" if sky_ink(c, m.night) != "w" else "k"
    used = c.fit(20, 42, w("week"), "ck", 44, 260, ink)
    last = m.today + timedelta(days=5)
    c.fit(32 + used, 40, f"{w.day_month_short(m.today)} – {w.day_month_short(last)}", "cm", 23, 330 - used, ink)
    wide = c.w / 6
    for number in range(6):
        on = m.today + timedelta(days=number)
        x = number * wide
        first = number == 0
        c.box(x, top, wide, 52, "k" if first else "w")
        c.box(x, top, wide, 2)
        c.box(x, top + 52, wide, 2)
        c.fit(x + 10, top + 35, w.short(on), "cm", 23, 54, "w" if first else "k")
        c.text(x + wide - 10, top + 43, str(on.day), "ck", 46, "y" if first else "k", "rs", "w")
        if number:
            c.dots(x, top + 56, c.h - 4, down=True)
        y = top + 108
        if found := m.day(on):
            c.icon(x + 30, top + 78, ICONS.get(found.condition, "weather-cloudy"), 42, sky_colour(found.condition))
            c.text(x + wide - 12, top + 87, w.degrees(found.high), "ck", 28, anchor="rs")
        else:
            y = top + 66
        collected = m.bins_on(on)
        bottom = c.h - (50 if collected or number == 5 else 8)
        events = m.events_on(on)
        fits = int((bottom - y) // 60)
        for index, event in enumerate(events[:fits]):
            c.box(x + 8, y, 7, 50, event.ink)
            hour = f"{event.start:%H:%M}" if event.start and not w.time(event.start) else ""
            c.fit(x + 22, y + 19, w.time(event.start) if event.start else hour or "•", "cb", 21, wide - 26)
            title = event.title
            if index == fits - 1 and len(events) > fits:
                title = f"{c.shorten(title, 'm', 22, wide - 66)} +{len(events) - fits}"
            c.fit(x + 22, y + 45, title, "m", 22, wide - 26, least=0.82)
            y += 60
        if collected:
            tag(c, x + 8, c.h - 46, wide - 16, collected)
    c.text(c.w - 10, c.h - 14, stamp, "cm", 16, anchor="rs") if not m.bins_on(last) else None


def tag(c: Canvas, x: float, y: float, wide: float, collected: list) -> None:
    """The bins of a day of the week."""
    ink = collected[0].ink if c.has(collected[0].ink) or c.grey else "w"
    c.box(x, y, wide, 36, ink, radius=5, line="k")
    text = c.on(ink)
    c.icon(x + 18, y + 17, "trash-can", 28, text)
    c.fit(x + 36, y + 26, names(collected), "cb", 22, wide - 42, text)


SCREENS = {"day": day, "weather": weather, "bins": bins, "home": home, "week": week}
