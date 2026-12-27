"""The upright panels, the small ones and the shelf labels: one list, dressed in the style of the display."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from .canvas import Canvas
from .gazette import engraving, front
from .landscape import banner
from .model import ICONS, Model
from .parts import coming, every, head, hours, hours_flat, names, sky_colour, span, tomorrow_line
from .scenes import landscape, sky_ink
from .scenes import poster as scene
from .words import Words


@dataclass(frozen=True)
class Row:
    """A line of a list."""

    left: str
    text: str
    ink: str = "k"
    icon: str = ""
    right: str = ""


def rows(m: Model, w: Words, screen: str) -> list[Row]:
    """What a screen tells, as a list."""
    if screen == "weather":
        return [
            Row(
                w.short(day.on),
                w.condition(day.condition),
                sky_colour(day.condition),
                ICONS.get(day.condition, "weather-cloudy"),
                span(day, w),
            )
            for day in m.days
            if day.on > m.today
        ]
    if screen == "bins":
        return [
            Row(w.short(item.on), item.name, item.ink, "trash-can", w.day_month_short(item.on)) for item in coming(m)
        ]
    if screen == "home":
        alerts = {alert.name for alert in m.alerts}
        found = [Row("", room.name, "k", "thermometer", room.temperature) for room in m.rooms]
        return found + [
            Row("", thing.name, thing.ink, thing.icon, thing.state) for thing in m.things if thing.name not in alerts
        ]
    if screen == "week":
        found = []
        for number in range(7):
            on = m.today + timedelta(days=number)
            for index, event in enumerate(m.events_on(on)):
                found.append(
                    Row(
                        w.short(on) if not index else "",
                        event.title,
                        event.ink,
                        "",
                        w.time(event.start) if event.start else "",
                    )
                )
        return found
    return [Row(w.time(event.start) if event.start else "•", event.title, event.ink) for event in m.events_on(m.today)]


def table(
    c: Canvas,
    found: list[Row],
    x: float,
    y: float,
    room: float,
    bottom: float,
    *,
    size: float,
    step: float,
    count: bool = True,
) -> None:
    """Draw a list down to `bottom`. With `count`, the last line says how many are left out."""
    fits = max(1, int((bottom - y + step * 0.3) // step))
    hour = any(row.left for row in found)
    column = size * 3.05 if hour else 0
    for number, row in enumerate(found[:fits]):
        base = y + number * step
        used = (
            c.text(x + room, base, c.shorten(row.right, "cb", size - 2, room * 0.42), "cb", size - 2, anchor="rs")
            if row.right
            else 0
        )
        if hour:
            c.fit(x + column, base, row.left, "cb", size - 2, column, anchor="rs")
        start = x + column + (10 if hour else 0)
        if row.icon:
            c.icon(start + size * 0.55, base - size * 0.32, row.icon, size * 1.2, row.ink)
            start += size * 1.4
        else:
            c.box(start, base - size * 0.82, 7, size, row.ink)
            start += 18
        wide = x + room - start - used - (8 if used else 0)
        if count and number == fits - 1 and len(found) > fits:
            more = f"+{len(found) - fits}"
            wide -= c.width(more, "m", size - 2) + 8 + (size * 0.7 if used else 0)  # apart from the value
            c.text(start + c.fit(start, base, row.text, "m", size, wide) + 8, base, more, "m", size - 2)
        else:
            c.fit(start, base, row.text, "m", size, wide)
        if step > 24:
            c.dots(x, base + step - size - 4 * step / 50, x + room)


def tall(c: Canvas, m: Model, w: Words, stamp: str, screen: str, style: str) -> None:
    """A panel that stands upright."""
    first = head(m, w, screen)
    found = rows(m, w, screen)
    foot = c.h - (110 if style != "gazette" else 92)
    if style == "gazette":
        side = first.side or (w("collection", w.day_month(m.bins_out[0].on)) if screen == "bins" and m.bins_out else "")
        y = front(c, m, w, stamp, first.text, side)
        height = min(188, (c.h - y) * (0.36 if c.h > 760 else 0.26))
        engraving(c, m, w, 24, y + 4, c.w - 48, height)
        y += height + 60
        size, step = 25, 44
    elif style == "poster":
        height = 330 - max(0, 800 - c.h) * 0.7
        figure = w.degrees(m.temperature) if screen == "weather" else str(m.today.day)
        ink = scene(c, m, c.w, height, figure)
        c.fit(18, 46, w.capitals(w.weekday(m.today)), "ck", 44, 250, ink)
        c.fit(c.w - 16, 46, w.capitals(w.month(m.today)), "ck", 44, 180, ink, "rs")
        c.box(0, height, c.w, 4)
        banner(
            c,
            height + 4,
            type(first)(first.icon, first.text, "", "r" if first.ink == "k" else first.ink, first.mark),
            height=84,
            size=38,
        )
        y = height + 132
        size, step = 31, 56
    else:
        height = max(130, 230 - max(0, 800 - c.h) * 0.6)
        landscape(c, m, 0, 0, c.w, 60 + height, scene=height)
        ink = "w" if sky_ink(c, m.night) != "w" else "k"
        used = c.text(c.w - 18, 48, w.degrees(m.temperature), "ck", 48, ink, "rs") if m.temperature is not None else 0
        c.fit(20, 48, w.full(m.today), "ck", 42, c.w - 54 - used, ink, least=0.6)
        banner(c, 60 + height, type(first)(first.icon, first.text, "", first.ink, first.mark), height=58, size=28)
        y = height + 160
        size, step = 29, 48
    sky = screen in ("day", "weather") and bool(m.hours) and style != "poster"
    bottom = foot - (130 if sky else 20)
    if found:
        table(c, found, 20, y, c.w - 40, bottom, size=size, step=step, count=screen != "weather")
    else:
        c.fit(20, y, w("no_bins") if screen == "bins" else w("nothing"), "m", size, c.w - 40)
    if sky:
        c.box(20, bottom + 8, c.w - 40, 2)
        hours(c, m, w, 20, bottom + 14, c.w - 40, 5, 44)
    if style == "poster" and m.hours:
        c.box(0, foot, c.w, 110)
        hours_flat(c, m, w, 4, foot + 2, c.w - 8, 4)
        c.text(c.w - 10, c.h - 8, stamp, "cm", 16, "w", "rs")
        return
    ink = "k"
    if style == "gazette":
        c.box(16, foot, c.w - 32, 2)
        c.box(16, foot + 4, c.w - 32, 1)
    else:
        c.box(0, foot, c.w, 110)
        ink = "w"
    c.text(20, foot + 32, w("tomorrow").capitalize(), "cb", 26, "y" if ink == "w" else "r", other=ink)
    c.text(c.w - 18, foot + 30, stamp, "cm", 17, ink, "rs")
    for number, (icon, text) in enumerate(tomorrow_line(m, w)[: 4 if style != "gazette" else 2]):
        x = 20 + number % 2 * (c.w - 40) / 2
        base = foot + 62 + number // 2 * 34
        c.icon(x + 14, base - 8, icon, 28, ink)
        c.fit(x + 36, base, text, "m", 21, (c.w - 40) / 2 - 44, ink)


def medium(c: Canvas, m: Model, w: Words, stamp: str, screen: str) -> None:
    """A small panel, around 400 by 300."""
    first = head(m, w, screen)
    top = max(60, c.h - 156)
    landscape(c, m, 0, 0, c.w, top)
    banner(
        c,
        top,
        type(first)(
            first.icon,
            first.text,
            first.side if len(first.side) < 12 else "",
            "r" if first.ink == "k" and c.has("r") else first.ink,
            first.mark,
        ),
        height=36,
        size=21,
    )
    found = rows(m, w, screen)
    if found:
        table(c, found, 10, top + 57, c.w - 20, c.h - 18, size=20, step=28, count=screen != "weather")
    else:
        c.fit(12, top + 64, w("no_bins") if screen == "bins" else w("nothing"), "m", 20, c.w - 24)
    c.box(0, c.h - 24, c.w, 24, "w")
    c.box(0, c.h - 24, c.w, 1)
    used = c.text(c.w - 8, c.h - 6, stamp, "cm", 16, anchor="rs")
    sky = f"  {w.degrees(m.temperature)}, {w.condition(m.condition).lower()}" if m.condition else ""
    c.fit(10, c.h - 6, w.full(m.today) + sky, "cm", 17, c.w - 26 - used)


def label(c: Canvas, m: Model, w: Words, stamp: str, screen: str) -> None:
    """A shelf label, around 296 by 128."""
    if screen == "bins":
        out = m.bins_out
        rest = coming(m)
        first = out or ([item for item in rest if item.on == rest[0].on] if rest else [])
        rest = rest if out else rest[len(first) :]
        ink = first[0].ink if first else "g"
        c.box(0, 0, 104, c.h, ink)
        c.icon(52, 64, "trash-can" if first else "check-circle-outline", 96, c.on(ink) if c.has(ink) or c.grey else "w")
        room = c.w - 122
        c.fit(116, 28, w("tonight") if out else w.full(first[0].on) if first else "", "cm", 22, room)
        c.fit(116, 66, names(first) or w("no_bins"), "ck", 36, room, least=0.5)
        c.box(116, 76, room, 2)
        for number, item in enumerate(rest[:2]):
            c.fit(116, 98 + number * 21, f"{w.short(item.on)} {item.on.day} : {item.name}", "m", 18, room)
        return
    if screen == "home" and m.rooms:
        room = m.rooms[0]
        c.box(0, 0, c.w, 30)
        used = c.text(c.w - 8, 21, stamp, "cm", 16, "w", "rs")
        c.fit(10, 22, room.name, "cb", 21, c.w - 30 - used, "w")
        end = 10 + c.text(10, 88, room.temperature, "ck", 62, "r" if m.alerts else "k")
        c.text(max(end + 14, 166), 60, room.humidity, "b", 22)
        first = head(m, w, "home")
        c.box(0, 98, c.w, 30, first.ink)
        c.icon(18, 113, first.icon, 22, c.on(first.ink))
        c.fit(34, 120, first.text, "cb", 19, c.w - 44, c.on(first.ink))
        return
    if screen in ("day", "week"):
        first = head(m, w, screen)
        c.box(0, 0, c.w, 30)
        c.fit(10, 22, w.full(m.today), "cb", 20, c.w - 60, "w")
        c.text(c.w - 8, 22, w.degrees(m.temperature) if m.temperature is not None else stamp, "cb", 20, "w", "rs")
        c.icon(20, 47, first.icon, 26, "r" if first.ink == "r" else "k")
        c.fit(38, 54, first.text, "b", 20, c.w - 46)
        c.box(8, 62, c.w - 16, 2)
        found = rows(m, w, screen)
        if found:
            table(c, found, 8, 84, c.w - 16, 124, size=18, step=21)
        else:
            c.fit(10, 90, w("nothing"), "m", 18, c.w - 20)
        return
    c.icon(46, 38, ICONS.get(m.condition, "weather-cloudy"), 64)
    end = 92 + c.text(92, 58, w.degrees(m.temperature), "ck", 58)
    c.fit(c.w - 10, 30, w.condition(m.condition), "cb", 22, c.w - 20 - end, "r", "rs")
    first = head(m, w, "weather")
    if m.spell() and c.width(first.text, "cm", 15) < c.w - 20 - end:
        c.fit(c.w - 10, 54, first.text, "cm", 17, c.w - 20 - end, anchor="rs")
    c.box(8, 72, c.w - 16, 2)
    found = every(m, int(c.w // 58))
    for number, hour in enumerate(found):
        step = (c.w - 16) / len(found)
        middle = 8 + step * (number + 0.5)
        c.text(middle, 89, w.hour(hour.at), "cm", 15, anchor="ms")
        c.icon(middle - 12, 108, ICONS.get(hour.condition, "weather-cloudy"), 24)
        c.text(middle + 3, 114, w.degrees(hour.temperature), "b", 16)
