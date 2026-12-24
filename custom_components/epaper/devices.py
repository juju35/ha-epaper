"""The panels known: size, inks, and how the picture reaches them."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .const import CONF_DELIVERY, CONF_HEIGHT, CONF_INKS, CONF_MODEL, CONF_ORIENTATION, CONF_WIDTH
from .draw import Panel

URL = "url"
TRMNL = "trmnl"
TRMNL_CLOUD = "trmnl_cloud"
OPENDISPLAY = "opendisplay"
OPENEPAPERLINK = "open_epaper_link"
GICISKY = "gicisky"
FRAIMIC = "fraimic"
SCRIPT = "script"
DELIVERIES = (URL, TRMNL, TRMNL_CLOUD, OPENDISPLAY, OPENEPAPERLINK, GICISKY, FRAIMIC, SCRIPT)
CUSTOM = "custom"


@dataclass(frozen=True)
class Model:
    """A panel of the shops."""

    name: str
    width: int
    height: int
    inks: str
    delivery: str = URL


MODELS: dict[str, Model] = {
    "trmnl_og": Model('TRMNL (7.5")', 800, 480, "bw", TRMNL),
    "trmnl_og_grey": Model('TRMNL (7.5"), 4 greys', 800, 480, "grey4", TRMNL),
    "trmnl_x": Model('TRMNL X (10.3")', 1872, 1404, "grey16", TRMNL),
    "reterminal_e1001": Model('Seeed reTerminal E1001 (7.5")', 800, 480, "bw"),
    "reterminal_e1002": Model('Seeed reTerminal E1002 (7.3", colour)', 800, 480, "colour6"),
    "reterminal_e1004": Model('Seeed reTerminal E1004 (13.3", colour)', 1200, 1600, "colour6"),
    "xiao_75": Model('Seeed XIAO ePaper Panel (7.5")', 800, 480, "bw"),
    "inkplate_6": Model("Inkplate 6", 800, 600, "grey16"),
    "inkplate_10": Model("Inkplate 10", 1200, 825, "grey16"),
    "inkplate_6color": Model("Inkplate 6COLOR", 600, 448, "colour7"),
    "fraimic_13": Model('Fraimic (13.3", colour)', 1600, 1200, "colour6", FRAIMIC),
    "kindle_6": Model('Kindle 6" (600 × 800)', 600, 800, "grey16"),
    "kindle_pw": Model("Kindle Paperwhite (758 × 1024)", 758, 1024, "grey16"),
    "kindle_pw4": Model("Kindle Paperwhite (1072 × 1448)", 1072, 1448, "grey16"),
    "kindle_oasis": Model("Kindle Oasis (1264 × 1680)", 1264, 1680, "grey16"),
    "generic_73": Model('7.3", 6 colours (800 × 480)', 800, 480, "colour6"),
    "generic_75": Model('7.5", black and white (800 × 480)', 800, 480, "bw"),
    "generic_75r": Model('7.5", black, white, red (800 × 480)', 800, 480, "bwr"),
    "generic_133": Model('13.3", 6 colours (1600 × 1200)', 1600, 1200, "colour6"),
    "label_21": Model('Label 2.1", black, white, red (250 × 128)', 250, 128, "bwr", OPENEPAPERLINK),
    "label_29": Model('Label 2.9", black, white, red (296 × 128)', 296, 128, "bwr", OPENEPAPERLINK),
    "label_29y": Model('Label 2.9", black, white, red, yellow (296 × 128)', 296, 128, "bwry", OPENEPAPERLINK),
    "label_42": Model('Label 4.2", black, white, red (400 × 300)', 400, 300, "bwr", OPENEPAPERLINK),
    "label_42y": Model('Label 4.2", black, white, red, yellow (400 × 300)', 400, 300, "bwry", OPENEPAPERLINK),
    "label_102": Model('Label 10.2", black, white, red (960 × 640)', 960, 640, "bwr", GICISKY),
}


@dataclass(frozen=True)
class Hung:
    """A panel on its wall: what is drawn, and the quarter turns the picture needs to suit the electronics."""

    panel: Panel
    turn: int
    delivery: str


def hung(data: Mapping[str, Any]) -> Hung:
    """The panel of a display, from its settings."""
    model = MODELS.get(data[CONF_MODEL])
    width = model.width if model else int(data[CONF_WIDTH])
    height = model.height if model else int(data[CONF_HEIGHT])
    inks = model.inks if model else data[CONF_INKS]
    orientation = data.get(CONF_ORIENTATION, "landscape")
    upright = orientation.startswith("portrait")
    turn = 180 if orientation.endswith("flipped") else 0
    if upright != (height > width):
        width, height = height, width
        turn += 90
    return Hung(Panel(width, height, inks), turn, data[CONF_DELIVERY])
