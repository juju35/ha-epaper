"""The inks of the panels: what each can print, and how a picture is brought down to them."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from PIL import Image

# The tones of the pigments, used to mix them and to show the screen in a dashboard.
PAPER = {
    "k": (33, 33, 36),
    "w": (232, 231, 224),
    "r": (168, 44, 36),
    "y": (222, 190, 38),
    "b": (38, 86, 152),
    "g": (58, 118, 76),
    "o": (200, 104, 40),
}
# What is sent to the panel: pure colours, that no firmware mistakes for another one.
PURE = {
    "k": (0, 0, 0),
    "w": (255, 255, 255),
    "r": (255, 0, 0),
    "y": (255, 255, 0),
    "b": (0, 0, 255),
    "g": (0, 255, 0),
    "o": (255, 128, 0),
}
# On a grey panel, each accent has its own grey.
GREY_ACCENT = {"k": 20, "w": 255, "r": 70, "y": 200, "b": 85, "g": 115, "o": 150}

INKS = {
    "bw": "kw",
    "bwr": "kwr",
    "bwy": "kwy",
    "bwry": "kwry",
    "colour6": "kwrybg",
    "colour7": "kwrybgo",
    "grey4": "",
    "grey16": "",
}
GREYS = {"grey4": 4, "grey16": 16}

_BAYER = (
    np.array(
        [
            [0, 32, 8, 40, 2, 34, 10, 42],
            [48, 16, 56, 24, 50, 18, 58, 26],
            [12, 44, 4, 36, 14, 46, 6, 38],
            [60, 28, 52, 20, 62, 30, 54, 22],
            [3, 35, 11, 43, 1, 33, 9, 41],
            [51, 19, 59, 27, 49, 17, 57, 25],
            [15, 47, 7, 39, 13, 45, 5, 37],
            [63, 31, 55, 23, 61, 29, 53, 21],
        ]
    )
    // 4
)
_WEIGHT = np.array([0.55, 0.75, 0.35])
_STEPS = 16


def tones(inks: str, *, pure: bool = False) -> np.ndarray:
    """The colours of a palette, as rows of red, green, blue."""
    if levels := GREYS.get(inks):
        grey = np.round(np.linspace(0, 255, levels)).astype(np.uint8)
        return np.stack([grey] * 3, axis=1)
    source = PURE if pure else PAPER
    return np.array([source[ink] for ink in INKS[inks]], np.uint8)


@lru_cache(maxsize=16)
def _mix(inks: str, colours: tuple[int, ...]) -> np.ndarray:
    """For each colour, the sixteen inks whose average is the closest to it, from the darkest to the lightest."""
    palette = tones(inks).astype(float)
    keys = np.array(colours)
    target = np.stack([keys >> 16, keys >> 8 & 255, keys & 255], axis=1).astype(float)
    own = 0.03 * (((palette[None] - target[:, None]) ** 2) * _WEIGHT).sum(2)
    total = np.zeros_like(target)
    picks = np.empty((len(keys), _STEPS), np.int64)
    for step in range(_STEPS):
        mean = (total[:, None] + palette[None]) / (step + 1)
        picks[:, step] = np.argmin((((mean - target[:, None]) ** 2) * _WEIGHT).sum(2) + own, axis=1)
        total += palette[picks[:, step]]
    # One ink nearly alone: a flat area rather than a few lost dots.
    for index in range(len(palette)):
        picks[(picks == index).sum(1) >= _STEPS - 1] = index
    order = np.argsort((palette[picks] * [0.3, 0.59, 0.11]).sum(2), axis=1, kind="stable")
    return np.take_along_axis(picks, order, axis=1)


def reduce(picture: Image.Image, inks: str) -> Image.Image:
    """Bring a picture down to the inks: an ordered pattern, still and crisp, that suits flat drawings."""
    pixels = np.asarray(picture.convert("RGB")).astype(np.int64)
    height, width = pixels.shape[:2]
    if inks == "grey16":
        return Image.fromarray(tones(inks)[_grey_index(pixels, 16)])
    pixels = np.minimum(pixels + 4, 255) // 8 * 8
    keys, inverse = np.unique(pixels[..., 0] << 16 | pixels[..., 1] << 8 | pixels[..., 2], return_inverse=True)
    pattern = np.tile(_BAYER, (height // 8 + 1, width // 8 + 1))[:height, :width]
    index = _mix(inks, tuple(int(key) for key in keys))[inverse.reshape(height, width), pattern]
    return Image.fromarray(tones(inks)[index])


def _grey_index(pixels: np.ndarray, levels: int) -> np.ndarray:
    grey = (pixels * [0.299, 0.587, 0.114]).sum(2)
    return np.round(grey / 255 * (levels - 1)).astype(np.uint8)


def to_index(picture: Image.Image, inks: str) -> np.ndarray:
    """The number of the ink of each pixel of a finished screen."""
    pixels = np.asarray(picture).astype(np.int64)
    if levels := GREYS.get(inks):
        return _grey_index(pixels, levels)
    palette = tones(inks).astype(np.int64)
    keys, inverse = np.unique(pixels[..., 0] << 16 | pixels[..., 1] << 8 | pixels[..., 2], return_inverse=True)
    colours = np.stack([keys >> 16, keys >> 8 & 255, keys & 255], axis=1)
    nearest = ((colours[:, None] - palette[None]) ** 2).sum(2).argmin(1).astype(np.uint8)
    return nearest[inverse.reshape(pixels.shape[:2])]


def flat(picture: Image.Image, inks: str) -> Image.Image:
    """Bring a picture down to the nearest inks, without any pattern."""
    return Image.fromarray(tones(inks)[to_index(picture.convert("RGB"), inks)])
