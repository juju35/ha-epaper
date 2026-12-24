"""Draw a display again, or let another TRMNL take its place."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import EpaperConfigEntry
from .devices import TRMNL
from .entity import DisplayEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant, entry: EpaperConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the buttons of each display."""
    for display in entry.runtime_data.displays.values():
        buttons: list[ButtonEntity] = [RedrawButton(entry.runtime_data, display, "redraw")]
        if display.hung.delivery == TRMNL:
            buttons.append(PairButton(entry.runtime_data, display, "pair"))
        async_add_entities(buttons, config_subentry_id=display.id)


class RedrawButton(DisplayEntity, ButtonEntity):
    """Read the house again and draw the display."""

    async def async_press(self) -> None:
        """Draw."""
        model = await self.coordinator.house.async_read(force=True)
        await self.coordinator.async_show(self.display, model, force=True)


class PairButton(DisplayEntity, ButtonEntity):
    """Forget the TRMNL, so that the next one takes the display."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False

    async def async_press(self) -> None:
        """Forget the device."""
        self.display.memory.mac = self.display.memory.key = ""
        self.display.memory.paired = False
        self.display.seen = self.display.voltage = self.display.signal = None
        await self.coordinator.async_save()
        self.display.tell()
