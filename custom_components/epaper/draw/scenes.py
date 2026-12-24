"""The landscapes, put together from their layers according to the weather, the hour and the bins at the gate."""

from __future__ import annotations

from PIL import Image, ImageDraw

from .canvas import Canvas, art
from .inks import PAPER, reduce
from .model import Model

UNIT = 210  # the height of the scene, whose layers are 800 wide
GATE = 376  # where the first bin stands


def _tint(picture: Image.Image, tone: tuple[int, int, int]) -> Image.Image:
    """A white drawing turned to a colour; its black lines stay black."""
    red, green, blue, alpha = picture.split()
    bands = [
        band.point([round(value * part / 255) for value in range(256)])
        for band, part in zip((red, green, blue), tone, strict=True)
    ]
    return Image.merge("RGBA", (*bands, alpha))


def sky_ink(c: Canvas, night: bool) -> str:
    """The ink of the sky."""
    return ("b" if c.has("b") else "k") if night else "w"


def _fit(name: str, width: int, height: int) -> Image.Image:
    return art(name).resize((width, height), Image.Resampling.LANCZOS)


def landscape(
    c: Canvas,
    m: Model,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    night: bool | None = None,
    wide: bool = False,
    bins: bool = True,
    scene: float | None = None,
) -> None:
    """The house and its surroundings, against the right edge of the box, `scene` high under the open sky."""
    night = m.night if night is None else night
    width, tall = c.px(w), c.px(h)
    height = c.px(max(scene or h, 0 if wide else w * 0.2625 if scene is None else 0))
    scale = height / UNIT
    full = round(800 * scale)
    picture = Image.new("RGBA", (width, max(tall, height)), (*c.rgb(sky_ink(c, night)), 255))
    left = width - full
    down = picture.height - height
    falling = "front-snow" if m.condition in ("snowy", "snowy-rainy") else "front-rain" if m.rainy else ""
    sky = (
        "night"
        if night
        else "dark"
        if m.rainy
        else "sun"
        if m.condition in ("", "sunny", "partlycloudy", "windy", "windy-variant", "clear-night")
        else "cloud"
    )
    land = ("night" if night else "day") + ("-snow" if m.snowy else "")
    picture.alpha_composite(_crop(_fit(f"sky-{sky}", full, height), left), (max(0, left), down))
    if wide:
        size = round(1474 * scale)
        picture.alpha_composite(_crop(_fit(f"wide-{land}", size, height), width - size), (max(0, width - size), down))
    else:
        picture.alpha_composite(_crop(_fit(f"land-{land}", full, height), left), (max(0, left), down))
    if bins:
        for number, item in enumerate(m.bins_out[:2]):
            size = 1.12 * scale
            drawn = _tint(art("bin"), PAPER[item.ink] if item.ink != "k" else (90, 90, 94)).resize(
                (round(40 * size), round(49 * size)), Image.Resampling.LANCZOS
            )
            place = left + round((GATE + number * 31) * scale - 20 * size)
            if place >= 0:
                picture.alpha_composite(drawn, (place, down + round(198 * scale - 44 * size)))
    if falling:
        picture.alpha_composite(_crop(_fit(falling, full, height), left), (max(0, left), down))
    c.paste(picture.crop((0, picture.height - tall, width, picture.height)), x, y)


def _crop(layer: Image.Image, left: int) -> Image.Image:
    """Cut what falls off the left edge."""
    return layer.crop((-left, 0, layer.width, layer.height)) if left < 0 else layer


def big_bin(c: Canvas, x: float, y: float, h: float, ink: str, ground: str) -> None:
    """A bin as tall as the box."""
    height = c.px(h)
    drawn = _tint(art("bin"), c.rgb(ink, "w") if ink != "k" else (90, 90, 94)).resize(
        (round(height * 40 / 49), height), Image.Resampling.LANCZOS
    )
    sheet = Image.new("RGBA", drawn.size, (*c.rgb(ground, "w"), 255))
    sheet.alpha_composite(drawn)
    c.paste(sheet, x, y, plain=ink != "k")


def poster(c: Canvas, m: Model, w: float, h: float, figure: str, *, night: bool | None = None) -> str:
    """A big figure planted in a landscape, in flat colours. Returns the ink of a text laid on its sky."""
    night = m.night if night is None else night
    snow = m.snowy
    dark = night or snow or not c.coloured
    sky = ("b" if dark else "y") if c.coloured else "k"
    c.box(0, 0, w, h, sky)
    if not snow:
        disc = c.rgb("y" if night else "r") if c.coloured else (119, 119, 122)
        size = c.px(w * (0.26 if night else 0.34))
        sun = Image.new("RGBA", (c.px(w), c.px(h)), (*c.rgb(sky), 255))
        big = Image.new("L", (size * 4, size * 4), 0)
        _ellipse(big)
        sun.paste(
            (*disc, 255),
            (c.px(w * 0.72) - size, c.px(h * 0.36) - size),
            big.resize((size * 2, size * 2), Image.Resampling.LANCZOS),
        )
        c.paste(sun, 0, 0)
    ink = "w" if dark else "k"
    size = c.size_for(figure, "ck", h * 0.64, w * 0.9, 60)
    c.text(w / 2, h - 58, figure, "ck", size, ink, "ms", stroke_width=c.px(6), stroke_fill=c.rgb(sky))
    c.text(w / 2, h - 58, figure, "ck", size, ink, "ms")
    if snow:
        for number in range(34):
            place = (number * 73 % 97 / 97 * (w - 12) + 6, number * 41 % 89 / 89 * (h - 190) + 104)
            c.disc(*place, 1.6 + number % 3 * 0.8, "w")
    kind = ("night" if night or snow else "day") + ("-snow" if snow else "")
    layer = art(f"poster-{300 if w < 420 else 480}-{kind}-{'colour' if c.coloured else 'mono'}")
    height = round(layer.height * c.px(w) / layer.width)
    layer = layer.resize((c.px(w), height), Image.Resampling.LANCZOS)
    top = c.px(h) - height
    foot = c.image.crop((0, top, c.px(w), c.px(h))).convert("RGBA")
    foot.alpha_composite(layer)
    c.image.paste(_only(c, foot, layer), (0, top))
    return ink


def _only(c: Canvas, foot: Image.Image, layer: Image.Image) -> Image.Image:
    """Bring down the drawing alone: what is behind it is already in the inks."""
    done = reduce(foot, c.inks)
    behind = c.image.crop((0, 0, 1, 1)).resize(foot.size)
    behind.paste(foot.convert("RGB"))
    mask = layer.getchannel("A").point(lambda value: 255 if value else 0)
    return Image.composite(done, behind, mask)


def _ellipse(mask: Image.Image) -> None:
    ImageDraw.Draw(mask).ellipse((0, 0, mask.width - 1, mask.height - 1), fill=255)
