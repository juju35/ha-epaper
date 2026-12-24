"""Style « poster »: one big figure, flat colours, large letters. It reads from across the room."""

from __future__ import annotations

from datetime import timedelta

from .canvas import Canvas
from .landscape import tag
from .model import ICONS, Model
from .parts import Head, agenda, coming, head, hours_flat, names, sky_colour, tomorrow_line
from .scenes import big_bin
from .scenes import poster as scene
from .words import Words


def _side(c: Canvas, m: Model, w: Words, wide: float, figure: str, lines: tuple[str, str], right: str = "") -> None:
    """The figure on the left, under two lines."""
    ink = scene(c, m, wide, c.h, figure)
    used = c.text(wide - 16, 50, right, "ck", 50, ink, "rs") + 12 if right else 0
    c.fit(20, 50, w.capitals(lines[0]), "ck", 50, wide - 36 - used, ink, least=0.55)
    c.fit(20, 86, lines[1], "cb", 32, wide - 40, ink)
    c.box(wide, 0, 4, c.h, "k" if c.has("r") or c.grey else "w")


def _block(c: Canvas, x: float, h: Head, *, height: float) -> None:
    """The sentence, as a block of colour."""
    ground = "r" if h.ink == "k" else h.ink
    c.box(x, 0, c.w - x, height, ground)
    ink = c.on(ground)
    if not c.has(ground):
        c.box(x, height - 3, c.w - x, 3, "w")
    room = c.w - x - 150
    large = 46
    while large > 34 and any(line.endswith("…") for line in c.lines(h.text, "ck", large, room, 2)):
        large -= 2
    lines = c.lines(h.text, "ck", large, room, 2)
    if len(lines) == 1:
        size = c.size_for(lines[0], "ck", 56, room, 40)
        base = height / 2 + (0 if h.side else size * 0.35)
        c.text(x + 22, base, lines[0], "ck", size, ink)
        if h.side:
            c.fit(x + 24, base + 40, h.side, "b", 30, room, ink)
    else:
        for number, line in enumerate(lines):
            c.fit(x + 22, height / 2 - 10 + number * 48, line, "ck", large, room, ink)
    c.icon(
        c.w - 66,
        height / 2,
        h.icon.removesuffix("-outline") if h.icon.startswith("trash") else h.icon,
        100,
        h.mark if h.ink == "k" else ink,
        "w",
    )


def _hours(c: Canvas, m: Model, w: Words, x: float, foot: str, count: int) -> None:
    c.box(x, c.h - 116, c.w - x, 116)
    hours_flat(c, m, w, x + 8, c.h - 116, c.w - x - 16, count)
    c.fit(x + 20, c.h - 9, foot, "m", 19, c.w - x - 40, "w")


def day(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The day."""
    wide = 296
    _side(
        c,
        m,
        w,
        wide,
        str(m.today.day),
        (w.weekday(m.today), w.month(m.today)),
        w.degrees(m.temperature) if m.temperature is not None else "",
    )
    x = wide + 4
    _block(c, x, head(m, w, "day"), height=122)
    room = c.h - 122 - 116
    events = m.events_on(m.today)
    most = int((room - 44) // 62)
    if events:
        agenda(
            c,
            events,
            w,
            x + 20,
            172 + (room - 242) * 0.3,
            c.w - x - 40,
            most=most,
            size=33,
            step=62,
            column=104,
            line=True,
        )
    else:
        c.icon(x + 60, 122 + room / 2, "calendar-blank-outline", 76)
        c.fit(x + 112, 134 + room / 2, w("nothing"), "m", 34, c.w - x - 130)
    line = " · ".join(text for _, text in tomorrow_line(m, w)[:3])
    _hours(c, m, w, x, w.pair(w("tomorrow"), line) if line else w("updated", stamp), 5)


def weather(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The weather."""
    wide = 360
    _side(
        c,
        m,
        w,
        wide,
        w.degrees(m.temperature) if m.temperature is not None else str(m.today.day),
        (w("outside"), w("feels", w.degrees(m.feels)) if m.feels is not None else w.condition(m.condition)),
    )
    x = wide + 4
    found = head(m, w, "weather")
    _block(c, x, Head(found.icon, found.text, found.side or (w("wind", m.wind) if m.wind else ""), "y"), height=140)
    days = [item for item in m.days if item.on > m.today]
    room = c.h - 140 - 116
    count = min(len(days), int(room // 56))
    step = room / max(1, count)
    for number, item in enumerate(days[:count]):
        y = 140 + step * number + step * 0.68
        c.fit(x + 22, y, w.weekday(item.on), "m", 32, 160)
        c.icon(x + 218, y - 11, ICONS.get(item.condition, "weather-cloudy"), 52, sky_colour(item.condition))
        c.text(x + 326, y, w.degrees(item.low), "cm", 34, anchor="rs")
        c.text(c.w - 22, y, w.degrees(item.high), "ck", 42, anchor="rs")
        if number:
            c.box(x + 20, 140 + step * number, c.w - x - 40, 2)
    _hours(c, m, w, x, w("updated", stamp), 4)


def bins(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The bins."""
    out = m.bins_out
    rest = coming(m)
    if out:
        first, label = out, w("tonight")
    else:
        first = [item for item in rest if item.on == rest[0].on] if rest else []
        rest = rest[len(first) :]
        label = w.full(first[0].on) if first else ""
    ink = first[0].ink if first else "w"
    ground = ink if ink != "k" and c.has(ink) else "w"
    top = c.h - 128
    c.box(0, 0, c.w, top, ground)
    text = c.on(ground)
    if first:
        big_bin(c, 20, 14, top - 14, ink, ground)
    else:
        c.icon(150, top / 2, "check-circle-outline", 220, text)
    c.fit(326, 84 + (top - 352) * 0.3, w.capitals(label), "ck", 62, 456, text)
    c.fit(322, 196 + (top - 352) * 0.4, names(first) or w("no_bins"), "ck", 120, 458, text, least=0.34)
    if first:
        c.box(326, top - 118, 456, 72, "w" if text == "w" else "k", radius=10)
        c.fit(
            554,
            top - 72,
            w("collection", w.day_month(first[0].on)),
            "ck",
            40,
            430,
            "k" if text == "w" else "w",
            "ms",
            least=0.5,
        )
    c.box(0, top, c.w, 128)
    for number, item in enumerate(rest[:3]):
        x = 22 + number * 262
        c.fit(x, top + 44, item.name, "ck", 38, 226, "w")
        c.fit(x, top + 76, w.weekday(item.on), "b", 25, 226, "y", other="w")
        c.fit(x, top + 106, w.day_month(item.on), "cm", 22, 226, "w")
        if number:
            c.box(x - 18, top + 18, 2, 92, "w")
    c.text(c.w - 10, c.h - 6, stamp, "cm", 15, "w", "rs")


def home(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The house."""
    wide = 296
    first = m.rooms[0] if m.rooms else None
    figure = (
        first.temperature.split(",")[0].split(".")[0].rstrip("°") + "°"
        if first
        else w.degrees(m.temperature)
        if m.temperature is not None
        else str(m.today.day)
    )
    _side(
        c,
        m,
        w,
        wide,
        figure,
        (first.name if first else w("home"), first.humidity if first and first.humidity else stamp),
    )
    x = wide + 4
    _block(c, x, head(m, w, "home"), height=130)
    y = 130.0
    rooms = m.rooms[1:4]
    for number, room in enumerate(rooms):
        cell = (c.w - x - 20) / len(rooms)
        middle = x + 10 + cell * (number + 0.5)
        c.fit(middle, y + 40, room.name, "m", 28, cell - 16, anchor="ms")
        c.fit(middle, y + 102, room.temperature, "ck", 58, cell - 12, anchor="ms")
        if number:
            c.box(x + 10 + cell * number, y + 18, 2, 90)
    if rooms:
        y += 122
        c.box(x + 20, y, c.w - x - 40, 2)
    alerts = {alert.name for alert in m.alerts}
    things = [thing for thing in m.things if thing.name not in alerts]
    count = min(len(things), int((c.h - y - 12) // 42))
    step = (c.h - y - 8) / max(1, count)
    for number, thing in enumerate(things[:count]):
        base = y + step * number + step / 2 + 11
        c.icon(x + 36, base - 11, thing.icon, 38, thing.ink)
        used = c.text(c.w - 22, base, c.shorten(thing.state, "ck", 29, 230), "ck", 29, anchor="rs")
        c.fit(x + 66, base, thing.name, "m", 28, c.w - x - 100 - used)
    if not m.rooms and not things:
        c.fit(x + 22, 200, w("nothing_followed"), "m", 28, c.w - x - 40)


def week(c: Canvas, m: Model, w: Words, stamp: str) -> None:
    """The week."""
    c.box(0, 0, c.w, 132)
    x = 0.0
    for number in range(6):
        on = m.today + timedelta(days=number)
        first = number == 0
        wide = 170 if first else 126
        ink = "k"
        if first:
            c.box(0, 0, wide, c.h, "r")
            ink = "w"
        c.fit(x + 14, 34, w.capitals(w.short(on).rstrip(".")), "cb", 26, wide - 24, "w")
        c.text(x + 10, 118, str(on.day), "ck", 92 if first else 78, "y" if first else "w", other="w")
        y = 148.0
        if found := m.day(on):
            c.icon(
                x + 36,
                164,
                ICONS.get(found.condition, "weather-cloudy"),
                50,
                "w" if first else sky_colour(found.condition),
            )
            c.text(x + wide - 12, 177, w.degrees(found.high), "ck", 36, ink, "rs")
            y = 204
        collected = m.bins_on(on)
        events = m.events_on(on)
        fits = int((c.h - y - (52 if collected else 10)) // 66)
        for index, event in enumerate(events[:fits]):
            c.fit(x + 14, y + 22, w.time(event.start) if event.start else "•", "ck", 26, wide - 22, ink)
            title = event.title
            if index == fits - 1 and len(events) > fits:
                title = f"{c.shorten(title, 'm', 24, wide - 66)} +{len(events) - fits}"
            c.fit(x + 14, y + 48, title, "m", 25, wide - 20, ink, least=0.8)
            y += 66
        if collected:
            tag(c, x + 8, c.h - 46, wide - 16, collected)
        if number > 1:
            c.dots(x, 140, c.h - 8, down=True)
        x += wide
    if not m.bins_on(m.today + timedelta(days=5)):
        c.text(c.w - 10, c.h - 10, stamp, "cm", 16, anchor="rs")


SCREENS = {"day": day, "weather": weather, "bins": bins, "home": home, "week": week}
