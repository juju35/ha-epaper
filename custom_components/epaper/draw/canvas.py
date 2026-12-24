"""Drawing straight in the inks of a panel, in units that do not depend on its size."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .inks import GREY_ACCENT, GREYS, INKS, PAPER, flat, reduce

ASSETS = Path(__file__).parent / "assets"
FONTS = {
    "r": "FiraSans-Regular",
    "m": "FiraSans-Medium",
    "b": "FiraSans-Bold",
    "cm": "FiraSansCondensed-Medium",
    "cb": "FiraSansCondensed-Bold",
    "ck": "FiraSansCondensed-ExtraBold",
    "sb": "Literata-Bold",
    "sk": "Literata-Black",
    "i": "icons",
}


@lru_cache(maxsize=256)
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(ASSETS / "fonts" / f"{FONTS[name]}.ttf"), size)


@lru_cache(maxsize=1)
def icons() -> dict[str, str]:
    """The icons of the font: name, character."""
    found: dict[str, int] = json.loads((ASSETS / "fonts" / "icons.json").read_text())
    return {name: chr(code) for name, code in found.items()}


@lru_cache(maxsize=24)
def art(name: str) -> Image.Image:
    """A layer of a scene."""
    with Image.open(ASSETS / "art" / f"{name}.png") as picture:
        return picture.convert("RGBA")


class Canvas:
    """A screen being drawn. Every length is in units; `k` turns them into pixels."""

    def __init__(self, width: int, height: int, inks: str, k: float) -> None:
        """Start from a blank sheet."""
        self.inks = inks
        self.k = k
        self.w = width / k
        self.h = height / k
        self.grey = inks in GREYS
        self.image = Image.new("RGB", (width, height), self.rgb("w"))
        self.draw = ImageDraw.Draw(self.image)
        self.draw.fontmode = "L" if inks == "grey16" else "1"

    def has(self, ink: str) -> bool:
        """Whether the panel prints this ink."""
        return ink in INKS[self.inks]

    @property
    def coloured(self) -> bool:
        """Whether the panel has enough inks for the coloured posters."""
        return self.has("b")

    def rgb(self, ink: str, other: str = "k") -> tuple[int, int, int]:
        """The tone of an ink, `other` when the panel does not have it."""
        if self.grey:
            step = 255 / (GREYS[self.inks] - 1)
            return (round(round(GREY_ACCENT[ink] / step) * step),) * 3
        return PAPER[ink if self.has(ink) else other]

    def on(self, ink: str) -> str:
        """The ink of a text laid on this one."""
        return "k" if ink == "w" or (ink in "yo" and (self.has(ink) or self.grey)) else "w"

    def px(self, value: float) -> int:
        """A length in pixels."""
        return round(value * self.k)

    # -- text -------------------------------------------------------------------------------------
    def width(self, text: str, font: str, size: float) -> float:
        """The length of a text."""
        return _font(font, max(6, self.px(size))).getlength(text) / self.k

    def text(
        self,
        x: float,
        y: float,
        text: str,
        font: str,
        size: float,
        ink: str = "k",
        anchor: str = "ls",
        other: str = "k",
        **extra: Any,
    ) -> float:
        """Write on a baseline, and return the length."""
        self.draw.text(
            (self.px(x), self.px(y)),
            text,
            font=_font(font, max(6, self.px(size))),
            fill=self.rgb(ink, other),
            anchor=anchor,
            **extra,
        )
        return self.width(text, font, size)

    def shorten(self, text: str, font: str, size: float, room: float) -> str:
        """Cut a text that is too long for the room."""
        if self.width(text, font, size) <= room:
            return text
        while text and self.width(f"{text}…", font, size) > room:
            text = text[:-1]
        return f"{text.rstrip(' ,.:;-')}…" if text else ""

    def size_for(self, text: str, font: str, size: float, room: float, least: float) -> float:
        """The largest size, down to `least`, at which a text fits."""
        while size > least and self.width(text, font, size) > room:
            size -= 1
        return size

    def fit(
        self,
        x: float,
        y: float,
        text: str,
        font: str,
        size: float,
        room: float,
        ink: str = "k",
        anchor: str = "ls",
        other: str = "k",
        least: float = 0.72,
    ) -> float:
        """Write a text in a room: a little smaller first, then cut."""
        size = self.size_for(text, font, size, room, size * least)
        return self.text(x, y, self.shorten(text, font, size, room), font, size, ink, anchor, other)

    def lines(self, text: str, font: str, size: float, room: float, most: int) -> list[str]:
        """Split a text into lines."""
        found = [""]
        for word in text.split():
            longer = f"{found[-1]} {word}".strip()
            if self.width(longer, font, size) <= room or not found[-1]:
                found[-1] = longer
            else:
                found.append(word)
        if len(found) > most:
            found = [*found[: most - 1], " ".join(found[most - 1 :])]
        return [self.shorten(line, font, size, room) for line in found]

    # -- shapes -----------------------------------------------------------------------------------
    def icon(self, x: float, y: float, name: str, size: float, ink: str = "k", other: str = "k") -> None:
        """An icon, by its centre."""
        glyph = icons().get(name) or icons()["information-outline"]
        self.draw.text(
            (self.px(x - size / 2), self.px(y + size * 0.375)),
            glyph,
            font=_font("i", max(8, self.px(size))),
            fill=self.rgb(ink, other),
            anchor="ls",
        )

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        ink: str | None = "k",
        *,
        radius: float = 0,
        line: str | None = None,
        thick: float = 2,
        other: str = "k",
    ) -> None:
        """A rectangle, filled, outlined or both."""
        left, top = self.px(x), self.px(y)
        right, bottom = max(left, self.px(x + w) - 1), max(top, self.px(y + h) - 1)
        self.draw.rounded_rectangle(
            (left, top, right, bottom),
            radius=self.px(radius),
            fill=self.rgb(ink, other) if ink else None,
            outline=self.rgb(line) if line else None,
            width=max(1, self.px(thick)) if line else 1,
        )

    def dots(self, x: float, y: float, x2: float, ink: str = "k", *, down: bool = False) -> None:
        """A dotted line, across, or `down` from y to x2."""
        size = max(1, int(self.k))
        start, end = (self.px(y), self.px(x2)) if down else (self.px(x), self.px(x2))
        other = self.px(x) if down else self.px(y)
        for place in range(start, end, size * 4):
            left, top = (other, place) if down else (place, other)
            self.draw.rectangle((left, top, left + size - 1, top + size - 1), fill=self.rgb(ink))

    def path(self, points: list[tuple[float, float]], ink: str, thick: float) -> None:
        """A broken line."""
        self.draw.line(
            [(self.px(x), self.px(y)) for x, y in points],
            fill=self.rgb(ink),
            width=max(1, self.px(thick)),
            joint="curve",
        )

    def disc(self, x: float, y: float, r: float, ink: str) -> None:
        """A dot."""
        self.draw.ellipse((self.px(x - r), self.px(y - r), self.px(x + r), self.px(y + r)), fill=self.rgb(ink))

    def paste(self, picture: Image.Image, x: float, y: float, *, plain: bool = False) -> None:
        """Lay a picture, brought down to the inks; `plain` for a drawing that needs no pattern."""
        self.image.paste((flat if plain else reduce)(picture, self.inks), (self.px(x), self.px(y)))
