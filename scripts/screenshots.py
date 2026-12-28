#!/usr/bin/env python3
"""Draws the captures of the README, with the invented house of sample_house.py.

pip install Pillow numpy && python3 scripts/screenshots.py
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "custom_components" / "epaper"))

import sample_house  # noqa: E402
from draw import Panel, Words, render  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "screenshots"
COLOUR, MONO = Panel(800, 480, "colour6"), Panel(800, 480, "bw")
MODELS = {
    "day": sample_house.MODEL,
    "weather": sample_house.SNOW,
    "bins": sample_house.EVENING,
    "week": sample_house.MODEL,
    "home": sample_house.OPEN,
}
# File: the house of its capture, when it is not that of its screen.
OWN = {
    "gazette-own-name": replace(sample_house.MODEL, masthead="The Maple Street Times"),
    "gazette-no-name": replace(sample_house.MODEL, masthead=""),
}
# File: panel, screen, style, width in the README.
SHOTS = {
    "landscape-day": (COLOUR, "day", "landscape"),
    "landscape-weather": (COLOUR, "weather", "landscape"),
    "landscape-bins": (COLOUR, "bins", "landscape"),
    "landscape-week": (COLOUR, "week", "landscape"),
    "landscape-home": (COLOUR, "home", "landscape"),
    "poster-day": (COLOUR, "day", "poster"),
    "poster-weather": (COLOUR, "weather", "poster"),
    "poster-bins": (COLOUR, "bins", "poster"),
    "poster-week": (COLOUR, "week", "poster"),
    "poster-home": (COLOUR, "home", "poster"),
    "gazette-day": (COLOUR, "day", "gazette"),
    "gazette-weather": (COLOUR, "weather", "gazette"),
    "gazette-bins": (COLOUR, "bins", "gazette"),
    "gazette-week": (COLOUR, "week", "gazette"),
    "gazette-home": (COLOUR, "home", "gazette"),
    "gazette-own-name": (COLOUR, "day", "gazette"),
    "gazette-no-name": (COLOUR, "day", "gazette"),
    "trmnl-day": (MONO, "day", "landscape"),
    "trmnl-poster": (MONO, "day", "poster"),
    "trmnl-gazette": (MONO, "day", "gazette"),
    "trmnl-x-day": (Panel(1872, 1404, "grey16"), "day", "landscape"),
    "portrait-landscape": (Panel(480, 800, "colour6"), "day", "landscape"),
    "portrait-poster": (Panel(480, 800, "colour6"), "day", "poster"),
    "portrait-gazette": (Panel(480, 800, "colour6"), "day", "gazette"),
    "label-42": (Panel(400, 300, "bwr"), "day", "landscape"),
    "label-bins": (Panel(296, 128, "bwry"), "bins", "landscape"),
    "label-weather": (Panel(296, 128, "bwry"), "weather", "landscape"),
    "label-home": (Panel(296, 128, "bwry"), "home", "landscape"),
}
# The same frame on the light and the dark pages: the paper has no dark theme.
FRAME = (247, 247, 245)


def framed(picture: Image.Image) -> Image.Image:
    """The screen in a plain frame."""
    if picture.width > 1000:
        picture = picture.resize((picture.width // 2, picture.height // 2), Image.Resampling.LANCZOS)
    edge = 20 if picture.width > 400 else 12
    sheet = Image.new("RGBA", (picture.width + 2 * edge, picture.height + 2 * edge), (0, 0, 0, 0))
    ImageDraw.Draw(sheet).rounded_rectangle(
        (0, 0, sheet.width - 1, sheet.height - 1), 14, fill=FRAME, outline=(200, 200, 196)
    )
    sheet.paste(picture, (edge, edge))
    return sheet


def main() -> None:
    """Draw every capture, and remove those that are no longer in the list."""
    OUT.mkdir(exist_ok=True)
    words = Words("en")
    for name, (panel, screen, style) in SHOTS.items():
        model = OWN.get(name) or MODELS[screen]
        picture = render(panel, model, words, screen, style, words.time(model.now)).image(pure=False).convert("RGB")
        framed(picture).save(OUT / f"{name}.png", optimize=True)
    for path in OUT.glob("*.png"):
        if path.stem not in SHOTS:
            path.unlink()


if __name__ == "__main__":
    main()
