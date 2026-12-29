"""The addresses the displays come to: the pictures, and the server a TRMNL expects."""

from __future__ import annotations

import hmac
import logging
import re
import secrets
from http import HTTPStatus
from ipaddress import ip_address
from typing import Any, ClassVar

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.network import is_cloud_connection
from homeassistant.util.network import is_local

from .const import DOMAIN
from .coordinator import EpaperCoordinator
from .devices import TRMNL
from .display import Display

_LOGGER = logging.getLogger(__name__)

MIME = {"png": "image/png", "bmp": "image/bmp", "jpg": "image/jpeg"}
MAC = re.compile(r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$")
MAX_LOG = 64 * 1024


@callback
def _displays(hass: HomeAssistant) -> list[tuple[EpaperCoordinator, Display]]:
    return [
        (entry.runtime_data, display)
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        for display in entry.runtime_data.displays.values()
    ]


def _at_home(request: web.Request) -> bool:
    """Whether a request comes from the network of the house."""
    try:
        return is_local(ip_address(request.remote or "")) and not is_cloud_connection(request.app["hass"])
    except ValueError:
        return False


def _number(value: str | None) -> float | None:
    try:
        return float(value or "")
    except ValueError:
        return None


class PictureView(HomeAssistantView):
    """The picture of a display. Its address holds a secret, for screens that cannot sign in."""

    url = "/api/epaper/{token}/{name}"
    name = "api:epaper:picture"
    requires_auth = False

    async def get(self, request: web.Request, token: str, name: str) -> web.StreamResponse:
        """Send the picture, or nothing new when the screen already has it."""
        hass = request.app["hass"]
        kind = name.rsplit(".", 1)[-1].lower()
        found = next(
            (
                display
                for _, display in _displays(hass)
                if hmac.compare_digest(display.memory.token.encode(), token.encode())
            ),
            None,
        )
        if found is None or kind not in MIME or not (drawn := found.drawn):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        found.met()
        found.tell()
        tag = f'"{drawn.mark}-{kind}"'
        headers = {"ETag": tag, "Cache-Control": "no-cache"}
        if request.headers.get("If-None-Match") == tag:
            return web.Response(status=HTTPStatus.NOT_MODIFIED, headers=headers)
        body = await hass.async_add_executor_job(lambda: drawn.picture.encode(kind, turn=found.hung.turn))
        return web.Response(body=body, content_type=MIME[kind], headers=headers)


class _TrmnlView(HomeAssistantView):
    """What the server of a TRMNL shares."""

    requires_auth = False

    @staticmethod
    def _mac(request: web.Request) -> str:
        mac = request.headers.get("ID", "").strip().upper()
        return mac if MAC.match(mac) else ""

    def _known(self, request: web.Request) -> tuple[EpaperCoordinator, Display] | None:
        """The display of a request, when its key is right."""
        mac, key = self._mac(request), request.headers.get("Access-Token", "")
        for coordinator, display in _displays(request.app["hass"]):
            if (
                display.hung.delivery == TRMNL
                and mac
                and display.memory.mac == mac
                and hmac.compare_digest(display.memory.key.encode(), key.encode())
            ):
                return coordinator, display
        return None


class TrmnlSetupView(_TrmnlView):
    """A TRMNL introduces itself: it takes the first display that waits for one."""

    url = "/api/epaper/trmnl/api/setup"
    extra_urls: ClassVar[list[str]] = ["/api/epaper/trmnl/api/setup/"]
    name = "api:epaper:trmnl:setup"

    async def get(self, request: web.Request) -> web.Response:
        """Give its key to a device."""
        mac = self._mac(request) if _at_home(request) else ""
        ours = [
            (coordinator, display)
            for coordinator, display in _displays(request.app["hass"])
            if display.hung.delivery == TRMNL
        ]
        found = next((pair for pair in ours if mac and pair[1].memory.mac == mac), None) or next(
            (pair for pair in ours if mac and not pair[1].memory.mac), None
        )
        # A MAC address is no secret: once the device has used its key, the key is not told again.
        if not found or (found[1].memory.mac == mac and found[1].memory.paired):
            return self.json(
                {
                    "status": 404,
                    "api_key": None,
                    "friendly_id": None,
                    "image_url": None,
                    "message": "No display waits for this device in Home Assistant",
                }
            )
        coordinator, display = found
        if display.memory.mac != mac:
            display.memory.mac = mac
            display.memory.key = secrets.token_urlsafe(24)
            display.memory.paired = False
            await coordinator.async_save()
        display.met()
        display.tell()
        return self.json(
            {
                "status": 200,
                "api_key": display.memory.key,
                "friendly_id": display.id[-6:].upper(),
                "image_url": f"{request.url.origin()}{display.path()}" if display.drawn else "",
                "message": "Welcome home",
            }
        )


class TrmnlDisplayView(_TrmnlView):
    """A TRMNL wakes up: where its picture is, and how long it can sleep."""

    url = "/api/epaper/trmnl/api/display"
    extra_urls: ClassVar[list[str]] = ["/api/epaper/trmnl/api/display/"]
    name = "api:epaper:trmnl:display"

    async def get(self, request: web.Request) -> web.Response:
        """Tell what to show."""
        found = self._known(request)
        base: dict[str, Any] = {
            "reset_firmware": False,
            "update_firmware": False,
            "firmware_url": None,
            "special_function": "none",
        }
        if found and not found[1].drawn:
            # Home Assistant is still starting: an error that a device tries again, its picture left on the paper. The
            # 202 of an unknown device would replace it.
            return self.json(
                {"status": HTTPStatus.SERVICE_UNAVAILABLE},
                status_code=HTTPStatus.SERVICE_UNAVAILABLE,
                headers={"Retry-After": "60"},
            )
        if not found:
            return self.json({"status": 202, "image_url": None, "filename": None, "refresh_rate": 60, **base})
        coordinator, display = found
        if not display.memory.paired:
            display.memory.paired = True
            await coordinator.async_save()
        await coordinator.async_show(display)
        display.met()
        if (voltage := _number(request.headers.get("Battery-Voltage"))) and 0 < voltage < 10:
            display.voltage = round(voltage, 2)
        if (signal := _number(request.headers.get("RSSI"))) and -120 < signal < 0:
            display.signal = round(signal)
        display.tell()
        return self.json(
            {
                "status": 0,
                "image_url": f"{request.url.origin()}{display.path()}",
                "filename": display.file_name,
                "refresh_rate": coordinator.wait(display),
                **base,
            }
        )


class TrmnlLogView(_TrmnlView):
    """A TRMNL tells its errors."""

    url = "/api/epaper/trmnl/api/log"
    extra_urls: ClassVar[list[str]] = ["/api/epaper/trmnl/api/log/"]
    name = "api:epaper:trmnl:log"

    async def post(self, request: web.Request) -> web.Response:
        """Keep the errors for the debug log, of a known device only."""
        if self._known(request):
            body = await request.content.read(MAX_LOG)
            _LOGGER.debug("A TRMNL reported: %s", body.decode(errors="replace")[:2000])
        return web.Response(status=HTTPStatus.NO_CONTENT)


VIEWS = (TrmnlSetupView, TrmnlDisplayView, TrmnlLogView, PictureView)
