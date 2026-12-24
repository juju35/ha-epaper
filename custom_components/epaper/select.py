"""What a display shows, and in which style."""

from __future__ import annotations

from typing import ClassVar

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import AUTO
from .coordinator import EpaperConfigEntry
from .draw import SCREENS, STYLES
from .entity import DisplayEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant, entry: EpaperConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the choices of each display."""
    for display in entry.runtime_data.displays.values():
        async_add_entities(
            [ScreenSelect(entry.runtime_data, display, "shown"), StyleSelect(entry.runtime_data, display, "style")],
            config_subentry_id=display.id,
        )


class _Choice(DisplayEntity, SelectEntity):
    """A choice kept from one start to the next."""

    _field: str

    @property
    def current_option(self) -> str:
        """What is chosen."""
        return getattr(self.display.memory, self._field)

    async def async_select_option(self, option: str) -> None:
        """Choose, and draw at once."""
        setattr(self.display.memory, self._field, option)
        await self.coordinator.async_save()
        await self.coordinator.async_show(self.display, force=True)


class ScreenSelect(_Choice):
    """The screen."""

    _field = "screen"
    _attr_options: ClassVar[list[str]] = [AUTO, *SCREENS]


class StyleSelect(_Choice):
    """The style."""

    _field = "style"
    _attr_options: ClassVar[list[str]] = list(STYLES)
