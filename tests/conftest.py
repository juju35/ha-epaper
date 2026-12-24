"""What the tests share."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime
from typing import Any

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.epaper.const import DOMAIN

NOW = datetime(2027, 1, 12, 13, 5, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration."""


@pytest.fixture(autouse=True)
def _clock(freezer: Any) -> Generator[None]:
    """Stop the clock."""
    freezer.move_to(NOW)
    yield


def display(**data: Any) -> ConfigSubentryData:
    """A display."""
    settings = {
        "model": "generic_75",
        "orientation": "landscape",
        "style": "landscape",
        "minutes": 15,
        "delivery": "url",
        **data,
    }
    return ConfigSubentryData(data=settings, subentry_type="display", title="Kitchen", unique_id=None)


def _event(day: int, summary: str, hour: int | None = None) -> dict[str, str]:
    if hour is None:
        return {"start": f"2027-01-{day:02d}", "end": f"2027-01-{day + 1:02d}", "summary": summary}
    return {
        "start": f"2027-01-{day:02d}T{hour:02d}:00:00+00:00",
        "end": f"2027-01-{day:02d}T{hour + 1:02d}:00:00+00:00",
        "summary": summary,
    }


CALENDARS = {
    "calendar.family": [_event(12, "Secret dentist", 15), _event(13, "Swimming", 14)],
    "calendar.bins": [_event(13, "Yellow bin"), _event(20, "Glass")],
}


@pytest.fixture
async def house(hass: HomeAssistant) -> HomeAssistant:
    """A house with what the screens tell."""
    await hass.config.async_set_time_zone("UTC")

    async def forecasts(call: ServiceCall) -> dict[str, Any]:
        hourly = [
            {"datetime": f"2027-01-12T{hour}:00:00+00:00", "condition": "snowy", "temperature": 1.4, "precipitation": 1}
            for hour in range(14, 22)
        ]
        daily = [
            {"datetime": f"2027-01-{day}T00:00:00+00:00", "condition": "cloudy", "temperature": 5.2, "templow": -2.1}
            for day in range(12, 18)
        ]
        return {call.data["entity_id"]: {"forecast": hourly if call.data["type"] == "hourly" else daily}}

    async def events(call: ServiceCall) -> dict[str, Any]:
        return {call.data["entity_id"]: {"events": CALENDARS[call.data["entity_id"]]}}

    hass.services.async_register("weather", "get_forecasts", forecasts, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("calendar", "get_events", events, supports_response=SupportsResponse.ONLY)
    hass.states.async_set(
        "weather.home",
        "partlycloudy",
        {"temperature": 4.2, "wind_speed": 17, "wind_speed_unit": "km/h", "supported_features": 3},
    )
    hass.states.async_set("calendar.family", "off")
    hass.states.async_set("calendar.bins", "off")
    hass.states.async_set("sensor.office", "16.24", {"friendly_name": "Office"})
    hass.states.async_set("binary_sensor.window", "off", {"device_class": "window", "friendly_name": "Office window"})
    hass.states.async_set("lock.door", "locked", {"friendly_name": "Front door"})
    hass.states.async_set(
        "sun.sun",
        "above_horizon",
        {"next_rising": "2027-01-13T08:00:00+00:00", "next_setting": "2027-01-12T17:00:00+00:00"},
    )
    return hass


FOLLOWED = {
    "weather": "weather.home",
    "calendars": ["calendar.family"],
    "bins": ["calendar.bins"],
    "rooms": ["sensor.office"],
    "openings": ["binary_sensor.window"],
    "things": ["lock.door"],
    "delay": 10,
}


async def start(hass: HomeAssistant, *displays: ConfigSubentryData, **followed: Any) -> MockConfigEntry:
    """Set the integration up."""
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(
        domain=DOMAIN, title="E-paper", data={**FOLLOWED, **followed}, subentries_data=list(displays or (display(),))
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry
