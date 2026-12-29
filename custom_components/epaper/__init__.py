"""E-paper: ready-made screens for the e-paper displays of the house."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .coordinator import EpaperConfigEntry, EpaperCoordinator
from .views import VIEWS

PLATFORMS = [Platform.BUTTON, Platform.IMAGE, Platform.SELECT, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Open the addresses of the displays."""
    for view in VIEWS:
        hass.http.register_view(view())
    return True


async def async_setup_entry(hass: HomeAssistant, entry: EpaperConfigEntry) -> bool:
    """Draw the displays, then follow the house."""
    coordinator = EpaperCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # The clock of a coordinator only runs while someone listens: the entities follow their display instead.
    entry.async_on_unload(coordinator.async_add_listener(lambda: None))
    entry.async_on_unload(coordinator.async_follow())
    entry.async_on_unload(coordinator.async_settle())
    entry.async_on_unload(entry.add_update_listener(_async_changed))
    return True


async def _async_changed(hass: HomeAssistant, entry: EpaperConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: EpaperConfigEntry) -> bool:
    """Stop."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: EpaperConfigEntry) -> None:
    """Forget the addresses and the keys."""
    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}", private=True).async_remove()
