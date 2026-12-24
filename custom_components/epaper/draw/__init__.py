"""Draws the screens. Knows nothing of Home Assistant: a model, some words and a panel give a picture."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from PIL import Image

from . import gazette, landscape, poster
from .canvas import Canvas
from .inks import GREYS, INKS, to_index, tones
from .model import Model
from .narrow import label, medium, tall
from .words import Words

SCREENS = ("day", "weather", "bins", "week", "home")
STYLES = {"landscape": landscape, "poster": poster, "gazette": gazette}


@dataclass(frozen=True)
class Panel:
    """A panel, as it hangs."""

    width: int
    height: int
    inks: str = "bw"


class Screen:
    """A finished screen: the number of the ink of each pixel."""

    def __init__(self, picture: Image.Image, inks: str) -> None:
        """Keep the inks of a drawing."""
        self.inks = inks
        self._index = to_index(picture, inks)

    def image(self, *, pure: bool = True, turn: int = 0) -> Image.Image:
        """A picture with the pure colours the panels expect, or with the tones of the paper."""
        height, width = self._index.shape
        picture = Image.frombytes("P", (width, height), self._index.tobytes())
        picture.putpalette(tones(self.inks, pure=pure).tobytes())
        return picture.rotate(-turn, expand=True) if turn else picture

    def encode(self, kind: str = "png", *, pure: bool = True, turn: int = 0) -> bytes:
        """The file of the picture: png, bmp or jpg."""
        picture = self.image(pure=pure, turn=turn)
        out = BytesIO()
        if kind == "png":
            levels = GREYS.get(self.inks) or len(INKS[self.inks])
            if self.inks == "bw":
                picture.convert("L").convert("1", dither=Image.Dither.NONE).save(out, "PNG", optimize=True)
            else:
                picture.save(out, "PNG", optimize=True, bits=2 if levels <= 4 else 4)
        elif kind == "bmp" and self.inks == "bw":
            picture.convert("L").convert("1", dither=Image.Dither.NONE).save(out, "BMP")
        elif kind == "bmp":
            picture.convert("RGB").save(out, "BMP")
        else:
            picture.convert("RGB").save(out, "JPEG", quality=92, subsampling=0)
        return out.getvalue()


def layout(width: int, height: int) -> tuple[str, float]:
    """The kind of layout of a panel, and the size of a unit in pixels."""
    if height < 200:
        return "label", height / 128
    if width < 700 and width >= height:
        return "medium", width / 400
    if height > width:
        return "tall", width / 480
    return "wide", width / 800


def render(panel: Panel, model: Model, words: Words, screen: str, style: str, stamp: str = "") -> Screen:
    """Draw a screen."""
    kind, k = layout(panel.width, panel.height)
    canvas = Canvas(panel.width, panel.height, panel.inks, k)
    if kind == "label":
        label(canvas, model, words, stamp, screen)
    elif kind == "medium":
        medium(canvas, model, words, stamp, screen)
    elif kind == "tall":
        tall(canvas, model, words, stamp, screen, style)
    else:
        STYLES[style].SCREENS[screen](canvas, model, words, stamp)
    return Screen(canvas.image, panel.inks)
