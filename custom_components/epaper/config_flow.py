"""What is followed, and the displays."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    ConfigEntrySelector,
    ConfigEntrySelectorConfig,
    DeviceSelector,
    DeviceSelectorConfig,
    EntityFilterSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import devices
from .const import (
    CONF_BINS,
    CONF_CALENDARS,
    CONF_DELAY,
    CONF_DELIVERY,
    CONF_DEVICE,
    CONF_FRAME,
    CONF_HEIGHT,
    CONF_INKS,
    CONF_MASTHEAD,
    CONF_MINUTES,
    CONF_MODEL,
    CONF_NO_MASTHEAD,
    CONF_OPENINGS,
    CONF_ORIENTATION,
    CONF_ROOMS,
    CONF_SCRIPT,
    CONF_STYLE,
    CONF_THINGS,
    CONF_WEATHER,
    CONF_WEBHOOK,
    CONF_WIDTH,
    DEFAULT_DELAY,
    DEFAULT_MINUTES,
    DOMAIN,
    ORIENTATIONS,
    SUBENTRY,
)
from .draw import STYLES
from .draw.inks import INKS

OPENING_CLASSES = ["door", "garage_door", "window", "opening", "moisture"]
TARGETS = {devices.OPENDISPLAY: "opendisplay", devices.OPENEPAPERLINK: "open_epaper_link", devices.GICISKY: "gicisky"}


def _entities(multiple: bool = True, **found: Any) -> EntitySelector:
    return EntitySelector(EntitySelectorConfig(filter=EntityFilterSelectorConfig(**found), multiple=multiple))


def _number(low: int, high: int, unit: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=low, max=high, step=1, mode=NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


def _choice(options: list[str], key: str) -> SelectSelector:
    return SelectSelector(SelectSelectorConfig(options=options, translation_key=key, mode=SelectSelectorMode.DROPDOWN))


FOLLOWED = vol.Schema(
    {
        vol.Optional(CONF_WEATHER): _entities(False, domain="weather"),
        vol.Optional(CONF_CALENDARS, default=[]): _entities(domain="calendar"),
        vol.Optional(CONF_BINS, default=[]): _entities(domain="calendar"),
        vol.Optional(CONF_ROOMS, default=[]): _entities(domain="sensor", device_class="temperature"),
        vol.Optional(CONF_OPENINGS, default=[]): _entities(domain="binary_sensor", device_class=OPENING_CLASSES),
        vol.Optional(CONF_THINGS, default=[]): EntitySelector(EntitySelectorConfig(multiple=True)),
        vol.Required(CONF_DELAY, default=DEFAULT_DELAY): _number(0, 240, "min"),
    }
)


class EpaperConfigFlow(ConfigFlow, domain=DOMAIN):
    """What the screens tell."""

    VERSION = 1

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        """The displays are added on the page of the integration."""
        return {SUBENTRY: DisplayFlow}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose what is followed."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="E-paper", data=user_input)
        return self.async_show_form(step_id="user", data_schema=FOLLOWED)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Change what is followed."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_and_abort(entry, data=user_input)
        return self.async_show_form(
            step_id="reconfigure", data_schema=self.add_suggested_values_to_schema(FOLLOWED, entry.data)
        )


class DisplayFlow(ConfigSubentryFlow):
    """A display: the panel, then the way to it."""

    def __init__(self) -> None:
        """Start from nothing."""
        self._data: dict[str, Any] = {}
        self._title = ""

    @property
    def _old(self) -> Mapping[str, Any]:
        return self._get_reconfigure_subentry().data if self.source == "reconfigure" else {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Choose the panel."""
        return await self._async_panel("user", user_input)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Change the panel."""
        return await self._async_panel("reconfigure", user_input)

    async def _async_panel(self, step: str, user_input: dict[str, Any] | None) -> SubentryFlowResult:
        if user_input is not None:
            self._title = user_input.pop(CONF_NAME).strip() or "E-paper"
            self._data = user_input
            if user_input[CONF_MODEL] == devices.CUSTOM:
                return await self.async_step_size()
            return await self.async_step_way()
        models = [SelectOptionDict(value=key, label=model.name) for key, model in devices.MODELS.items()]
        models.append(SelectOptionDict(value=devices.CUSTOM, label="…"))
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): TextSelector(),
                vol.Required(CONF_MODEL): SelectSelector(
                    SelectSelectorConfig(options=models, translation_key="model", mode=SelectSelectorMode.DROPDOWN)
                ),
                vol.Required(CONF_ORIENTATION, default=ORIENTATIONS[0]): _choice(list(ORIENTATIONS), "orientation"),
                vol.Required(CONF_STYLE, default=next(iter(STYLES))): _choice(list(STYLES), "style"),
                vol.Optional(CONF_MASTHEAD): TextSelector(),
                vol.Required(CONF_NO_MASTHEAD, default=False): BooleanSelector(),
                vol.Required(CONF_MINUTES, default=DEFAULT_MINUTES): _number(5, 1440, "min"),
            }
        )
        values = {**self._old, CONF_NAME: self._get_reconfigure_subentry().title} if self._old else {}
        return self.async_show_form(
            step_id=step, data_schema=self.add_suggested_values_to_schema(schema, values), last_step=False
        )

    async def async_step_size(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Describe a panel that is not in the list."""
        if user_input is not None:
            self._data |= {
                CONF_WIDTH: int(user_input[CONF_WIDTH]),
                CONF_HEIGHT: int(user_input[CONF_HEIGHT]),
                CONF_INKS: user_input[CONF_INKS],
            }
            return await self.async_step_way()
        schema = vol.Schema(
            {
                vol.Required(CONF_WIDTH, default=800): _number(200, 3200, "px"),
                vol.Required(CONF_HEIGHT, default=480): _number(100, 3200, "px"),
                vol.Required(CONF_INKS, default="bw"): _choice(list(INKS), "inks"),
            }
        )
        return self.async_show_form(
            step_id="size", data_schema=self.add_suggested_values_to_schema(schema, self._old), last_step=False
        )

    async def async_step_way(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Choose how the picture reaches the panel."""
        if user_input is not None:
            self._data[CONF_DELIVERY] = way = user_input[CONF_DELIVERY]
            if way in (devices.URL, devices.TRMNL):
                return self._finish()
            return await self.async_step_target()
        model = devices.MODELS.get(self._data[CONF_MODEL])
        default = self._old.get(CONF_DELIVERY) or (model.delivery if model else devices.URL)
        schema = vol.Schema(
            {vol.Required(CONF_DELIVERY, default=default): _choice(list(devices.DELIVERIES), "delivery")}
        )
        return self.async_show_form(step_id="way", data_schema=schema, last_step=False)

    async def async_step_target(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Choose where the picture is sent."""
        way = self._data[CONF_DELIVERY]
        errors: dict[str, str] = {}
        if user_input is not None:
            link = urlsplit(user_input.get(CONF_WEBHOOK, ""))
            if CONF_WEBHOOK in user_input and (link.scheme != "https" or not link.hostname):
                errors[CONF_WEBHOOK] = "https"
            else:
                self._data |= user_input
                return self._finish()
        if way in TARGETS:
            field: dict[Any, Any] = {
                vol.Required(CONF_DEVICE): DeviceSelector(DeviceSelectorConfig(integration=TARGETS[way]))
            }
        elif way == devices.FRAIMIC:
            field = {vol.Optional(CONF_FRAME): ConfigEntrySelector(ConfigEntrySelectorConfig(integration="fraimic"))}
        elif way == devices.SCRIPT:
            field = {vol.Required(CONF_SCRIPT): _entities(False, domain="script")}
        else:
            field = {vol.Required(CONF_WEBHOOK): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
        schema = self.add_suggested_values_to_schema(vol.Schema(field), user_input or self._old)
        return self.async_show_form(step_id="target", data_schema=schema, errors=errors)

    @callback
    def _finish(self) -> SubentryFlowResult:
        self._data[CONF_MINUTES] = int(self._data[CONF_MINUTES])
        if self.source == "reconfigure":
            return self.async_update_and_abort(
                self._get_entry(), self._get_reconfigure_subentry(), title=self._title, data=self._data
            )
        return self.async_create_entry(title=self._title, data=self._data)
