"""Reads the house, draws the displays and hands them their pictures."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SETTLE, SETTLE_EMPTY, SUBENTRY, UPDATE
from .deliver import PUSHED, SLOW_MINUTES, async_deliver
from .display import Display, Memory
from .draw.model import Model
from .draw.words import Words
from .house import House

_LOGGER = logging.getLogger(__name__)

type EpaperConfigEntry = ConfigEntry[EpaperCoordinator]


class EpaperCoordinator(DataUpdateCoordinator[Model]):
    """The displays of the house."""

    config_entry: EpaperConfigEntry

    def __init__(self, hass: HomeAssistant, entry: EpaperConfigEntry) -> None:
        """Prepare the house and its displays."""
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE, always_update=True)
        self.house = House(hass, entry.data)
        self.words = Words()
        self.displays: dict[str, Display] = {}
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}", private=True)
        self._lock = asyncio.Lock()
        self._sending: set[str] = set()
        # While Home Assistant starts, what is followed may not be there yet: the first picture waits for it (#8).
        self.settled = hass.state is CoreState.running
        self._started_at: datetime | None = None

    async def _async_setup(self) -> None:
        stored = await self._store.async_load() or {}
        for subentry in self.config_entry.subentries.values():
            if subentry.subentry_type == SUBENTRY:
                self.displays[subentry.subentry_id] = Display(subentry, Memory(**stored.get(subentry.subentry_id, {})))
        conditions = self.house.conditions()
        self.words = await self.hass.async_add_executor_job(
            Words, self.hass.config.language, self.hass.config.country or "", conditions
        )
        await self.async_save()

    async def async_save(self) -> None:
        """Keep the addresses, the keys and the choices."""
        await self._store.async_save({key: asdict(display.memory) for key, display in self.displays.items()})

    @callback
    def async_follow(self) -> CALLBACK_TYPE:
        """Read the house again as soon as something followed changes."""

        @callback
        def _changed(event: Event[EventStateChangedData]) -> None:
            old, new = event.data["old_state"], event.data["new_state"]
            if old is None or new is None or old.state != new.state:
                self.hass.async_create_task(self.async_request_refresh())

        return async_track_state_change_event(self.hass, self.house.followed, _changed)

    @callback
    def async_settle(self) -> CALLBACK_TYPE:
        """Once Home Assistant has started, draw what still waits, even if something followed never answers."""
        waits: list[CALLBACK_TYPE] = []

        async def _again(_now: datetime) -> None:
            if not self.settled:
                await self.async_refresh()

        async def _started(_hass: HomeAssistant) -> None:
            self._started_at = dt_util.utcnow()
            if not self.settled:
                waits.extend(async_call_later(self.hass, wait, _again) for wait in (SETTLE, SETTLE_EMPTY))
                await self.async_refresh()

        @callback
        def _stop() -> None:
            for stop in (at_started, *waits):
                stop()

        at_started = async_at_started(self.hass, _started)
        return _stop

    def _ready(self) -> bool:
        """Whether what is followed answers, or has been waited for long enough."""
        if not (missing := self.house.missing):
            return True
        if self._started_at is None:
            return False
        limit = SETTLE if len(missing) < len(self.house.followed) else SETTLE_EMPTY
        return dt_util.utcnow() - self._started_at >= limit

    async def _async_update_data(self) -> Model:
        # The forecasts and the calendars asked too early are asked again for the first picture.
        first = not self.settled
        model = await self.house.async_read(force=first)
        if first and not self._ready():
            return model
        self.settled = True
        for display in self.displays.values():
            await self.async_show(display, model, soon=first)
        return model

    async def async_show(
        self, display: Display, model: Model | None = None, *, force: bool = False, soon: bool = False
    ) -> None:
        """Draw a display again if it has something new to tell, then send it."""
        model = model or self.data
        if model is None:
            return
        async with self._lock:
            now = dt_util.now()
            drawn = await self.hass.async_add_executor_job(
                lambda: display.draw(model, self.words, now, force=force, soon=soon)
            )
            if drawn:
                display.drawn = drawn
        display.tell()
        self._async_plan(display)

    @callback
    def _async_plan(self, display: Display) -> None:
        """Send the picture on the side: over Bluetooth, it can take a minute."""
        due = display.hung.delivery in PUSHED and display.drawn is not None and display.sent != display.drawn.mark
        if due and display.id not in self._sending:
            self._sending.add(display.id)
            self.config_entry.async_create_background_task(
                self.hass, self._async_send(display), f"{DOMAIN} {display.id}"
            )

    async def _async_send(self, display: Display) -> None:
        drawn = display.drawn
        try:
            await self._async_hand(display)
        finally:
            self._sending.discard(display.id)
        display.tell()
        # Drawn again meanwhile: the new picture leaves in its turn.
        if not display.failed and display.drawn is not drawn:
            self._async_plan(display)

    async def _async_hand(self, display: Display) -> None:
        if (drawn := display.drawn) is None:
            return
        entity_id = er.async_get(self.hass).async_get_entity_id("image", DOMAIN, f"{display.id}_screen")
        try:
            await async_deliver(self.hass, display, entity_id)
        except (HomeAssistantError, aiohttp.ClientError, TimeoutError, ValueError) as err:
            if not display.failed:
                # Neither the address nor the picture: an error may hold them.
                reason = str(err) if type(err).__name__ == "DeliveryError" else type(err).__name__
                _LOGGER.warning("The picture of a display could not be sent (%s): %s", display.hung.delivery, reason)
            display.failed = True
            return
        display.failed = False
        display.sent = drawn.mark

    def wait(self, display: Display) -> int:
        """How long a display can sleep, in seconds: until the next picture, or just after midnight."""
        if not self.settled:
            return 60
        now = dt_util.now()
        midnight = dt_util.start_of_local_day(now + timedelta(days=1)) + timedelta(minutes=1)
        minutes = max(display.minutes, SLOW_MINUTES.get(display.hung.delivery, 1))
        return max(60, min(minutes * 60, int((midnight - now).total_seconds())))
