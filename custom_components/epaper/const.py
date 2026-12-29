"""Constants of the e-paper displays."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "epaper"
VERSION: Final = "1.1.0"
SUBENTRY: Final = "display"

# What is followed (the entry).
CONF_WEATHER: Final = "weather"
CONF_CALENDARS: Final = "calendars"
CONF_BINS: Final = "bins"
CONF_ROOMS: Final = "rooms"
CONF_OPENINGS: Final = "openings"
CONF_THINGS: Final = "things"
CONF_DELAY: Final = "delay"
DEFAULT_DELAY: Final = 10

# A display (a subentry).
CONF_MODEL: Final = "model"
CONF_WIDTH: Final = "width"
CONF_HEIGHT: Final = "height"
CONF_INKS: Final = "inks"
CONF_DELIVERY: Final = "delivery"
CONF_ORIENTATION: Final = "orientation"
CONF_STYLE: Final = "style"
CONF_MINUTES: Final = "minutes"
# The name at the top of the newspaper: empty, the usual one.
CONF_MASTHEAD: Final = "masthead"
CONF_NO_MASTHEAD: Final = "no_masthead"
CONF_DEVICE: Final = "device"
CONF_FRAME: Final = "frame"
CONF_SCRIPT: Final = "script"
CONF_WEBHOOK: Final = "webhook"
DEFAULT_MINUTES: Final = 15

ORIENTATIONS: Final = ("landscape", "portrait", "landscape_flipped", "portrait_flipped")
AUTO: Final = "auto"
# When the screen is left to choose, the bins are shown from this hour.
BINS_FROM: Final = 17

UPDATE: Final = timedelta(minutes=5)
# How long the first picture waits, once Home Assistant has started, for what is followed to answer; and when nothing
# at all does.
SETTLE: Final = timedelta(minutes=2)
SETTLE_EMPTY: Final = timedelta(minutes=10)
FORECAST: Final = timedelta(minutes=15)
AHEAD: Final = timedelta(days=8)
AHEAD_BINS: Final = timedelta(days=35)
