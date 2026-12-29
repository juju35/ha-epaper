"""The integration: what it reads, what it draws, and who gets the pictures."""

from __future__ import annotations

import base64
import json
from datetime import timedelta
from io import BytesIO
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.components.media_source import async_resolve_media
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from PIL import Image
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.epaper.const import DOMAIN, SUBENTRY
from custom_components.epaper.diagnostics import async_get_config_entry_diagnostics
from custom_components.epaper.display import masthead
from custom_components.epaper.house import bin_ink

from .conftest import FOLLOWED, NOW, display, start

MAC = "A8:03:2A:11:22:33"


def only(entry: Any) -> Any:
    """The only display."""
    return next(iter(entry.runtime_data.displays.values()))


async def test_reads_the_house(house: HomeAssistant) -> None:
    """The model holds what is followed."""
    model = (await start(house)).runtime_data.data
    assert (model.condition, model.temperature, model.wind) == ("partlycloudy", 4, "15 km/h")
    assert [event.title for event in model.events] == ["Secret dentist", "Swimming"]
    assert [(item.name, item.ink) for item in model.bins] == [("Yellow bin", "y"), ("Glass", "g")]
    assert (model.rooms[0].name, model.rooms[0].temperature) == ("Office", "16.0°")
    assert (model.things[0].name, model.things[0].ink) == ("Front door", "g")
    assert model.watched
    assert not model.alerts
    assert model.spell() == ("snow_from", model.hours[0].at)


async def test_an_empty_house_is_drawn(hass: HomeAssistant) -> None:
    """Nothing followed is not an error."""
    entry = await start(hass, weather=None, calendars=[], bins=[], rooms=[], openings=[], things=[])
    assert only(entry).drawn


@pytest.mark.parametrize(
    ("name", "ink"),
    [
        ("Bac jaune", "y"),
        ("Verre", "g"),
        ("Gelber Sack", "y"),
        ("Papier", "b"),
        ("Biodéchets", "r"),
        ("Ordures ménagères", "k"),
        ("Green waste", "g"),
    ],
)
def test_bin_inks(name: str, ink: str) -> None:
    """The ink of a bin comes from its name."""
    assert bin_ink(name) == ink


async def test_screen_chosen_by_itself(house: HomeAssistant, freezer: Any) -> None:
    """The bins from the end of the afternoon, the house when a window stays open."""
    entry = await start(house)
    assert only(entry).drawn.screen == "day"
    freezer.move_to(NOW.replace(hour=17, minute=10))
    await entry.runtime_data.async_refresh()
    assert only(entry).drawn.screen == "bins"
    house.states.async_set("binary_sensor.window", "on", {"device_class": "window", "friendly_name": "Office window"})
    await entry.runtime_data.async_refresh()
    assert only(entry).drawn.screen == "bins"
    freezer.tick(timedelta(minutes=11))
    await entry.runtime_data.async_refresh()
    assert only(entry).drawn.screen == "home"


async def test_drawn_only_when_it_tells_something_new(house: HomeAssistant, freezer: Any) -> None:
    """The same house gives the same picture; a change waits for its turn."""
    entry = await start(house)
    first = only(entry).drawn
    freezer.tick(timedelta(minutes=5))
    house.states.async_set("weather.home", "partlycloudy", {"temperature": 9, "supported_features": 3})
    await entry.runtime_data.async_refresh()
    assert only(entry).drawn is first
    freezer.tick(timedelta(minutes=11))
    await entry.runtime_data.async_refresh()
    second = only(entry).drawn
    assert second.mark != first.mark
    freezer.tick(timedelta(minutes=16))
    await entry.runtime_data.async_refresh()
    assert only(entry).drawn is second


async def test_reads_the_house_by_itself(house: HomeAssistant, freezer: Any) -> None:
    """Nothing followed changes: the clock is enough."""
    entry = await start(house)
    before = entry.runtime_data.data.now
    freezer.tick(timedelta(minutes=16))
    async_fire_time_changed(house)
    await house.async_block_till_done(wait_background_tasks=True)
    assert entry.runtime_data.data.now > before


async def test_first_picture_waits_for_the_house(house: HomeAssistant, freezer: Any) -> None:
    """While Home Assistant starts, no screen asks to choose what to follow (#8)."""
    states = {state.entity_id: state for state in house.states.async_all() if state.entity_id != "sun.sun"}
    for entity_id in states:
        house.states.async_remove(entity_id)
    house.set_state(CoreState.starting)
    entry = await start(house)
    assert only(entry).drawn is None
    assert only(entry).status == "waiting"
    house.set_state(CoreState.running)
    house.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await house.async_block_till_done(wait_background_tasks=True)
    assert only(entry).drawn is None
    # They come one after the other: the picture leaves with the last one, its forecasts and its events in it.
    for entity_id, state in states.items():
        assert only(entry).drawn is None
        house.states.async_set(entity_id, state.state, state.attributes)
        freezer.tick(timedelta(seconds=11))
        async_fire_time_changed(house)
        await house.async_block_till_done(wait_background_tasks=True)
    assert only(entry).drawn
    model = entry.runtime_data.data
    assert model.hours
    assert model.events
    assert model.bins
    assert model.rooms


@pytest.mark.parametrize(("there", "minutes"), [(["weather.home"], 2), ([], 10)])
async def test_first_picture_does_not_wait_forever(
    house: HomeAssistant, freezer: Any, there: list[str], minutes: int
) -> None:
    """An entity that never comes back does not keep the display waiting."""
    for state in house.states.async_all():
        if state.entity_id not in there:
            house.states.async_set(state.entity_id, "unavailable")
    house.set_state(CoreState.starting)
    entry = await start(house)
    house.set_state(CoreState.running)
    house.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await house.async_block_till_done(wait_background_tasks=True)
    for passed in range(1, minutes + 1):
        assert only(entry).drawn is None
        freezer.tick(timedelta(minutes=1, seconds=1 if passed == minutes else 0))
        async_fire_time_changed(house)
        await house.async_block_till_done(wait_background_tasks=True)
    assert only(entry).drawn


async def test_trmnl_that_wakes_up_during_a_start(house: HomeAssistant, hass_client_no_auth: Any, freezer: Any) -> None:
    """It keeps its picture and tries again: no false screen, nor the one of a device that is not paired."""
    weather = house.states.get("weather.home")
    house.states.async_set("weather.home", "unknown")
    house.set_state(CoreState.starting)
    entry = await start(house, display(model="trmnl_og", delivery="trmnl"))
    memory = only(entry).memory
    memory.mac, memory.key = MAC, "key"
    client = await hass_client_no_auth()
    url, headers = "/api/epaper/trmnl/api/display", {"ID": MAC, "Access-Token": "key"}
    answer = await client.get(url, headers=headers)
    assert (answer.status, answer.headers["Retry-After"]) == (503, "60")
    # Its key is still asked for: another device learns nothing
    stranger = await client.get(url, headers={**headers, "Access-Token": "wrong"})
    assert (stranger.status, (await stranger.json())["status"]) == (200, 202)
    house.states.async_set("weather.home", weather.state, weather.attributes)
    freezer.tick(timedelta(seconds=11))
    async_fire_time_changed(house)
    await house.async_block_till_done(wait_background_tasks=True)
    assert (await (await client.get(url, headers=headers)).json())["status"] == 0


async def test_a_start_sends_one_picture(house: HomeAssistant, freezer: Any) -> None:
    """Whatever the order in which the house comes back, the paper changes once."""
    states = [state for state in house.states.async_all() if state.entity_id != "sun.sun"]
    for state in states:
        house.states.async_set(state.entity_id, "unavailable")
    house.set_state(CoreState.starting)
    with patch("custom_components.epaper.coordinator.async_deliver") as deliver:
        entry = await start(house, display(delivery="script", script="script.frame"))
        for state in states:
            house.states.async_set(state.entity_id, state.state, state.attributes)
            freezer.tick(timedelta(seconds=11))
            async_fire_time_changed(house)
            await house.async_block_till_done(wait_background_tasks=True)
        house.set_state(CoreState.running)
        house.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
        await house.async_block_till_done(wait_background_tasks=True)
        freezer.tick(timedelta(minutes=11))
        async_fire_time_changed(house)
        await house.async_block_till_done(wait_background_tasks=True)
    assert only(entry).drawn
    assert deliver.call_count == 1


async def test_what_is_away_keeps_what_it_told(house: HomeAssistant, freezer: Any) -> None:
    """Forecasts and events outlive a short absence, and are asked again soon."""
    house.states.async_set("calendar.bins", "unavailable")
    entry = await start(house)
    assert not entry.runtime_data.data.bins
    house.states.async_set("calendar.bins", "off")
    freezer.tick(timedelta(minutes=6))
    await entry.runtime_data.async_refresh()
    first = entry.runtime_data.data
    assert len(first.bins) == 2
    for entity_id in ("weather.home", "calendar.family", "calendar.bins"):
        house.states.async_set(entity_id, "unavailable")
    freezer.tick(timedelta(hours=3))
    await entry.runtime_data.async_refresh()
    model = entry.runtime_data.data
    assert (model.events, model.bins, model.days) == (first.events, first.bins, first.days)
    # The hours that are over are not told.
    assert model.hours
    assert len(model.hours) < len(first.hours)


async def test_entities(house: HomeAssistant, hass_client: Any) -> None:
    """The choices are kept, and the image is the screen."""
    entry = await start(house)
    before = only(entry).drawn.mark
    await house.services.async_call(
        "select", "select_option", {"entity_id": "select.kitchen_shown", "option": "week"}, blocking=True
    )
    await house.services.async_call(
        "select", "select_option", {"entity_id": "select.kitchen_style", "option": "poster"}, blocking=True
    )
    assert only(entry).drawn.screen == "week"
    assert only(entry).drawn.mark != before
    status = house.states.get("sensor.kitchen_status")
    assert status.state == "ready"
    assert status.attributes["address"].endswith(f"{only(entry).memory.token}/screen.png")
    client = await hass_client()
    answer = await client.get("/api/image_proxy/image.kitchen_screen")
    assert answer.status == 200, await answer.text()
    assert Image.open(BytesIO(await answer.read())).size == (800, 480)
    token = only(entry).memory.token
    assert await house.config_entries.async_reload(entry.entry_id)
    assert (only(entry).memory.screen, only(entry).memory.style, only(entry).memory.token) == ("week", "poster", token)
    mark = only(entry).drawn.mark
    await house.services.async_call("button", "press", {"entity_id": "button.kitchen_redraw"}, blocking=True)
    assert only(entry).drawn.mark != mark


async def test_picture_address(house: HomeAssistant, hass_client_no_auth: Any) -> None:
    """The address needs its secret, and says when nothing changed."""
    entry = await start(house, display(orientation="portrait"))
    shown = only(entry)
    client = await hass_client_no_auth()
    assert (await client.get("/api/epaper/wrong/screen.png")).status == 404
    assert (await client.get(f"/api/epaper/{shown.memory.token}/screen.exe")).status == 404
    answer = await client.get(shown.path(fixed=True))
    picture = Image.open(BytesIO(await answer.read()))
    # Drawn upright, but the panel is read across.
    assert (shown.hung.panel.width, picture.size, picture.mode) == (480, (800, 480), "1")
    assert (await client.get(shown.path(fixed=True), headers={"If-None-Match": answer.headers["ETag"]})).status == 304
    for kind in ("bmp", "jpg"):
        assert Image.open(BytesIO(await (await client.get(shown.path(kind))).read())).size == (800, 480)
    assert shown.seen


async def test_trmnl(house: HomeAssistant, hass_client_no_auth: Any, freezer: Any) -> None:
    """A TRMNL is paired, gets its picture, and tells how it is."""
    entry = await start(house, display(model="trmnl_og", delivery="trmnl"))
    shown = only(entry)
    assert house.states.get("sensor.kitchen_status").state == "waiting"
    client = await hass_client_no_auth()
    base = "/api/epaper/trmnl/api"
    assert (await (await client.get(f"{base}/setup", headers={"ID": "nonsense"})).json())["status"] == 404
    answer = await (await client.get(f"{base}/setup", headers={"ID": MAC.lower(), "Model": "og"})).json()
    assert (answer["status"], bool(answer["api_key"])) == (200, True)
    # Until the device uses its key, it can ask for it again; another one finds no place left.
    assert (await (await client.get(f"{base}/setup/", headers={"ID": MAC})).json())["api_key"] == answer["api_key"]
    assert (await (await client.get(f"{base}/setup", headers={"ID": "A8:03:2A:11:22:44"})).json())["status"] == 404
    assert (await (await client.get(f"{base}/display", headers={"ID": MAC, "Access-Token": "wrong"})).json())[
        "status"
    ] == 202
    headers = {
        "ID": MAC,
        "Access-Token": answer["api_key"],
        "Battery-Voltage": "4.07",
        "RSSI": "-61",
        "FW-Version": "1.8.16",
    }
    told = await (await client.get(f"{base}/display", headers=headers)).json()
    assert (told["status"], told["refresh_rate"], told["reset_firmware"], told["update_firmware"]) == (
        0,
        900,
        False,
        False,
    )
    assert len(told["filename"]) <= 31
    # Its key is used: whoever knows the MAC address does not get it.
    again = await (await client.get(f"{base}/setup", headers={"ID": MAC})).json()
    assert (again["status"], again["api_key"]) == (404, None)
    picture = await client.get(told["image_url"].split("/", 3)[3].join(["/", ""]))
    body = await picture.read()
    assert picture.headers["Content-Type"] == "image/png"
    assert len(body) < 90_000
    assert Image.open(BytesIO(body)).size == (800, 480)
    assert (shown.voltage, shown.signal) == (4.07, -61)
    assert house.states.get("sensor.kitchen_battery_voltage").state == "4.07"
    assert (await (await client.get(f"{base}/display", headers=headers)).json())["filename"] == told["filename"]
    freezer.move_to(NOW.replace(hour=23, minute=55))
    assert (await (await client.get(f"{base}/display", headers=headers)).json())["refresh_rate"] == 360
    assert (await client.post(f"{base}/log", headers=headers, json={"logs": [{"message": "x"}]})).status == 204


async def test_trmnl_is_set_up_at_home(house: HomeAssistant, hass_client_no_auth: Any) -> None:
    """The key is not given to the internet, and is given again once the display is freed."""
    entry = await start(house, display(model="trmnl_og", delivery="trmnl"))
    shown = only(entry)
    client = await hass_client_no_auth()
    address = "/api/epaper/trmnl/api/setup"
    for away in (
        patch("custom_components.epaper.views.is_cloud_connection", return_value=True),
        patch("custom_components.epaper.views.is_local", return_value=False),
    ):
        with away:
            assert (await (await client.get(address, headers={"ID": MAC})).json())["status"] == 404
    assert not shown.memory.mac
    shown.memory.mac, shown.memory.key, shown.memory.paired = MAC, "old", True
    registry = er.async_get(house)
    button = registry.async_get_entity_id("button", DOMAIN, f"{shown.id}_pair")
    registry.async_update_entity(button, disabled_by=None)
    await entry.runtime_data.async_save()
    assert await house.config_entries.async_reload(entry.entry_id)
    assert only(entry).memory.paired
    await house.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    answer = await (await client.get(address, headers={"ID": MAC})).json()
    assert answer["status"] == 200
    assert answer["api_key"] not in (None, "old")


async def test_trmnl_x_picture_is_small_enough(house: HomeAssistant) -> None:
    """The firmware refuses a picture over 750,000 bytes."""
    entry = await start(house, display(model="trmnl_x", delivery="trmnl"))
    body = only(entry).drawn.picture.encode()
    assert Image.open(BytesIO(body)).size == (1872, 1404)
    assert len(body) < 750_000


async def test_trmnl_cloud(house: HomeAssistant, aioclient_mock: Any, freezer: Any, caplog: Any) -> None:
    """The picture goes to the webhook once; a refusal is told without its address, and tried again."""
    url = "https://trmnl.com/api/plugin_settings/secret/image"
    aioclient_mock.post(url, status=429)
    entry = await start(house, display(model="trmnl_og", delivery="trmnl_cloud", webhook=url))
    assert only(entry).status == "failed"
    assert "429" in caplog.text
    assert "secret" not in caplog.text
    aioclient_mock.clear_requests()
    aioclient_mock.post(url)
    await entry.runtime_data.async_refresh()
    await house.async_block_till_done(wait_background_tasks=True)
    await entry.runtime_data.async_refresh()
    await house.async_block_till_done(wait_background_tasks=True)
    assert only(entry).status == "sent"
    assert aioclient_mock.call_count == 1


@pytest.mark.parametrize(("way", "service"), [("open_epaper_link", "drawcustom"), ("gicisky", "write")])
async def test_labels(house: HomeAssistant, way: str, service: str) -> None:
    """The labels get the whole picture as one element."""
    calls: list[ServiceCall] = []
    house.services.async_register(way, service, calls.append)
    await start(house, display(model="label_29", delivery=way, device="abc"))
    [call] = calls
    assert call.data["device_id"] == ["abc"]
    [picture] = call.data["payload"]
    assert (picture["type"], picture["xsize"], picture["ysize"]) == ("dlimg", 296, 128)
    drawn = Image.open(BytesIO(base64.b64decode(picture["url"].split(",")[1])))
    assert drawn.size == (296, 128)
    assert {colour for _, colour in drawn.convert("RGB").getcolors()} <= {(0, 0, 0), (255, 255, 255), (255, 0, 0)}


async def test_opendisplay(house: HomeAssistant) -> None:
    """The action gets a media it can resolve."""
    assert await async_setup_component(house, "media_source", {})
    calls: list[ServiceCall] = []
    house.services.async_register("opendisplay", "upload_image", calls.append)
    entry = await start(house, display(delivery="opendisplay", device="abc"))
    [call] = calls
    assert (call.data["device_id"], call.data["dither_mode"]) == ("abc", "none")
    media = await async_resolve_media(house, call.data["image"]["media_content_id"], None)
    assert media.url == only(entry).path()


async def test_script_and_frame(house: HomeAssistant) -> None:
    """A script and a Fraimic frame get the address of the picture."""
    await house.config.async_update(internal_url="http://192.168.1.10:8123")
    calls: list[ServiceCall] = []
    house.services.async_register("script", "wall", calls.append)
    house.services.async_register("fraimic", "upload_image", calls.append)
    await start(
        house,
        display(delivery="script", script="script.wall"),
        display(model="fraimic_13", delivery="fraimic", frame="xyz"),
    )
    assert calls[0].data["url"].startswith("http://192.168.1.10:8123/api/epaper/")
    assert (calls[0].data["width"], calls[0].data["screen"]) == (800, "day")
    assert calls[1].data["config_entry_id"] == "xyz"


async def test_missing_integration_is_told(house: HomeAssistant, caplog: Any) -> None:
    """A delivery whose action does not exist says so."""
    entry = await start(house, display(model="label_29", delivery="gicisky", device="abc"))
    assert only(entry).status == "failed"
    assert "gicisky.write does not exist" in caplog.text


async def test_diagnostics_tell_nothing_private(house: HomeAssistant) -> None:
    """No name, address, event or entity id."""
    entry = await start(house)
    text = json.dumps(await async_get_config_entry_diagnostics(house, entry))
    for private in (
        "Kitchen",
        "dentist",
        "Yellow",
        "Office",
        "Front",
        "calendar.",
        "sensor.",
        only(entry).memory.token,
    ):
        assert private not in text


async def test_flows(house: HomeAssistant, aioclient_mock: Any) -> None:
    """Set up once, add a display in a few steps, change it."""
    aioclient_mock.post("https://trmnl.com/x")
    result = await house.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await house.config_entries.flow.async_configure(result["flow_id"], FOLLOWED)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    again = await house.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert again["reason"] == "single_instance_allowed"

    flows = house.config_entries.subentries
    result = await flows.async_init((entry.entry_id, SUBENTRY), context={"source": SOURCE_USER})
    panel = {"name": "Hall", "model": "custom", "orientation": "portrait", "style": "gazette", "minutes": 30}
    panel["masthead"] = "  The Maple\n Times "
    result = await flows.async_configure(result["flow_id"], panel)
    assert result["step_id"] == "size"
    result = await flows.async_configure(result["flow_id"], {"width": 960, "height": 640, "inks": "bwr"})
    result = await flows.async_configure(result["flow_id"], {"delivery": "trmnl_cloud"})
    result = await flows.async_configure(result["flow_id"], {"webhook": "http://trmnl.com/x"})
    assert result["errors"] == {"webhook": "https"}
    result = await flows.async_configure(result["flow_id"], {"webhook": "https://trmnl.com/x"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await house.async_block_till_done()
    shown = only(entry)
    assert (shown.name, shown.hung.panel.width, shown.hung.panel.height, shown.hung.turn) == ("Hall", 640, 960, 90)
    assert shown.masthead == "The Maple Times"

    context = {"source": "reconfigure", "subentry_id": shown.id}
    result = await flows.async_init((entry.entry_id, SUBENTRY), context=context)
    result = await flows.async_configure(
        result["flow_id"],
        {**panel, "name": "Wall", "no_masthead": True, "model": "trmnl_x", "orientation": "landscape"},
    )
    result = await flows.async_configure(result["flow_id"], {"delivery": "trmnl"})
    assert result["reason"] == "reconfigure_successful"
    await house.async_block_till_done()
    assert (only(entry).name, only(entry).hung.panel.width) == ("Wall", 1872)
    assert only(entry).masthead == ""


def test_masthead_of_an_older_display() -> None:
    """A display set up before the option keeps the usual name."""
    assert masthead({}) is None
    assert masthead({"masthead": " ", "no_masthead": False}) is None


async def test_removed(house: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    """The keys go with the integration."""
    entry = await start(house)
    key = f"{DOMAIN}.{entry.entry_id}"
    assert key in hass_storage
    assert await house.config_entries.async_remove(entry.entry_id)
    assert key not in hass_storage
