"""Diagnostics, without a name, an address, an event or an entity id."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONF_MODEL, VERSION
from .coordinator import EpaperConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: EpaperConfigEntry) -> dict[str, Any]:
    """What helps to understand a problem."""
    coordinator = entry.runtime_data
    model = coordinator.data
    return {
        "version": VERSION,
        "language": coordinator.words.language,
        "followed": {key: len(value) if isinstance(value, list) else bool(value) for key, value in entry.data.items()},
        "read": {
            name: len(getattr(model, name)) for name in ("hours", "days", "events", "bins", "rooms", "things", "alerts")
        },
        "displays": [
            {
                "model": display.data[CONF_MODEL],
                "panel": [display.hung.panel.width, display.hung.panel.height, display.hung.panel.inks],
                "turn": display.hung.turn,
                "delivery": display.hung.delivery,
                "minutes": display.minutes,
                "shown": display.memory.screen,
                "style": display.memory.style,
                "screen": display.drawn.screen if display.drawn else None,
                "status": display.status,
                "paired": bool(display.memory.mac),
            }
            for display in coordinator.displays.values()
        ],
    }
