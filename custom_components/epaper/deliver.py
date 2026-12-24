"""Hands the pictures to the displays that do not come for them."""

from __future__ import annotations

import base64
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url

from . import devices
from .const import CONF_DEVICE, CONF_FRAME, CONF_SCRIPT, CONF_WEBHOOK, DOMAIN
from .display import Display

PUSHED = {
    devices.TRMNL_CLOUD,
    devices.OPENDISPLAY,
    devices.OPENEPAPERLINK,
    devices.GICISKY,
    devices.FRAIMIC,
    devices.SCRIPT,
}
# TRMNL takes twelve pictures an hour.
SLOW_MINUTES = {devices.TRMNL_CLOUD: 5}


class DeliveryError(HomeAssistantError):
    """The picture could not be handed over."""


def address(hass: HomeAssistant, path: str) -> str:
    """The full address of a picture, on the network of the house first."""
    try:
        return f"{get_url(hass, prefer_external=False, allow_cloud=False)}{path}"
    except NoURLAvailableError as err:
        raise DeliveryError("Home Assistant has no address of its own: set it in Settings → System → Network") from err


async def _async_call(
    hass: HomeAssistant, domain: str, service: str, data: dict[str, Any], target: dict[str, Any] | None = None
) -> None:
    if not hass.services.has_service(domain, service):
        raise DeliveryError(f"the action {domain}.{service} does not exist: is its integration set up?")
    await hass.services.async_call(domain, service, data, blocking=True, target=target)


async def async_deliver(hass: HomeAssistant, display: Display, entity_id: str | None) -> None:
    """Send the picture of a display."""
    if not (drawn := display.drawn):
        return
    way = display.hung.delivery
    device = display.data.get(CONF_DEVICE)
    turn = display.hung.turn
    if way == devices.OPENDISPLAY:
        image = {"media_content_id": f"media-source://{DOMAIN}/{display.id}", "media_content_type": "image/png"}
        await _async_call(
            hass, "opendisplay", "upload_image", {"device_id": device, "image": image, "dither_mode": "none"}
        )
    elif way in (devices.OPENEPAPERLINK, devices.GICISKY):
        png = await hass.async_add_executor_job(lambda: drawn.picture.encode(turn=turn))
        width, height = display.hung.panel.width, display.hung.panel.height
        if turn % 180:
            width, height = height, width
        picture = {
            "type": "dlimg",
            "url": f"data:image/png;base64,{base64.b64encode(png).decode()}",
            "x": 0,
            "y": 0,
            "xsize": width,
            "ysize": height,
        }
        service = "drawcustom" if way == devices.OPENEPAPERLINK else "write"
        await _async_call(hass, way, service, {"payload": [picture], "background": "white"}, {"device_id": [device]})
    elif way == devices.FRAIMIC:
        data = {"url": address(hass, display.path())}
        if frame := display.data.get(CONF_FRAME):
            data["config_entry_id"] = frame
        await _async_call(hass, "fraimic", "upload_image", data)
    elif way == devices.SCRIPT:
        variables = {
            "url": address(hass, display.path()),
            "entity_id": entity_id,
            "name": display.name,
            "screen": drawn.screen,
            "width": display.hung.panel.width,
            "height": display.hung.panel.height,
        }
        script = str(display.data[CONF_SCRIPT]).split(".", 1)[-1]
        await _async_call(hass, "script", script, variables)
    elif way == devices.TRMNL_CLOUD:
        png = await hass.async_add_executor_job(lambda: drawn.picture.encode(turn=turn))
        session = async_get_clientsession(hass)
        async with session.post(
            display.data[CONF_WEBHOOK],
            data=png,
            headers={"Content-Type": "image/png"},
            timeout=30,
            allow_redirects=False,
        ) as answer:
            if answer.status >= 300:
                raise DeliveryError(f"TRMNL answered {answer.status}")
