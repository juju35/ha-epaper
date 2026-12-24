"""The screen of a display, as it looks on the wall."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import EpaperConfigEntry, EpaperCoordinator
from .display import Display
from .entity import DisplayEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: EpaperConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the screen of each display."""
    for display in entry.runtime_data.displays.values():
        async_add_entities([ScreenImage(hass, entry.runtime_data, display)], config_subentry_id=display.id)


class ScreenImage(DisplayEntity, ImageEntity):
    """The screen of a display."""

    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, coordinator: EpaperCoordinator, display: Display) -> None:
        """Take the picture already drawn."""
        DisplayEntity.__init__(self, coordinator, display, "screen")
        ImageEntity.__init__(self, hass)
        self._take()

    def _take(self) -> None:
        self._attr_image_last_updated = dt_util.as_utc(self.display.drawn.at) if self.display.drawn else None

    def _changed(self) -> None:
        self._take()
        super()._changed()

    async def async_image(self) -> bytes | None:
        """The screen, in the tones of the paper."""
        if not (drawn := self.display.drawn):
            return None
        return await self.hass.async_add_executor_job(lambda: drawn.picture.encode(pure=False))
