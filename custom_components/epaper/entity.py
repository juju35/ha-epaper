"""What the entities of a display share."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import CONF_MODEL, DOMAIN, VERSION
from .coordinator import EpaperCoordinator
from .devices import MODELS
from .display import Display


class DisplayEntity(Entity):
    """An entity of a display."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: EpaperCoordinator, display: Display, key: str) -> None:
        """Attach the entity to its display."""
        self.coordinator = coordinator
        self.display = display
        self._attr_translation_key = key
        self._attr_unique_id = f"{display.id}_{key}"
        model = MODELS.get(display.data[CONF_MODEL])
        panel = display.hung.panel
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, display.id)},
            name=display.name,
            model=model.name if model else f"{panel.width} × {panel.height}",
            sw_version=VERSION,
        )

    async def async_added_to_hass(self) -> None:
        """Listen to the display."""
        self.display.listeners.append(self._changed)
        self.async_on_remove(lambda: self.display.listeners.remove(self._changed))

    def _changed(self) -> None:
        self.async_write_ha_state()
