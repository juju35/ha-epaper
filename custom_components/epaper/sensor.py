"""What is known of a display."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory, UnitOfElectricPotential
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import EpaperConfigEntry, EpaperCoordinator
from .deliver import DeliveryError, address
from .devices import TRMNL, URL
from .display import Display
from .entity import DisplayEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class DisplaySensor(SensorEntityDescription):
    """A sensor of a display."""

    value: Callable[[Display], str | float | datetime | None]
    ways: tuple[str, ...] = ()


SENSORS = (
    DisplaySensor(
        key="status",
        device_class=SensorDeviceClass.ENUM,
        options=["waiting", "ready", "sent", "failed"],
        value=lambda display: display.status,
    ),
    DisplaySensor(
        key="drawn",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda display: display.drawn.at if display.drawn else None,
    ),
    DisplaySensor(
        key="seen", device_class=SensorDeviceClass.TIMESTAMP, value=lambda display: display.seen, ways=(TRMNL, URL)
    ),
    DisplaySensor(
        key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda display: display.voltage,
        ways=(TRMNL,),
    ),
    DisplaySensor(
        key="signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda display: display.signal,
        ways=(TRMNL,),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: EpaperConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensors of each display."""
    for display in entry.runtime_data.displays.values():
        async_add_entities(
            [
                DisplaySensorEntity(entry.runtime_data, display, item)
                for item in SENSORS
                if not item.ways or display.hung.delivery in item.ways
            ],
            config_subentry_id=display.id,
        )


class DisplaySensorEntity(DisplayEntity, SensorEntity):
    """A sensor of a display."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _unrecorded_attributes = frozenset({"address"})
    entity_description: DisplaySensor

    def __init__(self, coordinator: EpaperCoordinator, display: Display, description: DisplaySensor) -> None:
        """Take a description."""
        super().__init__(coordinator, display, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | float | datetime | None:
        """The value."""
        return self.entity_description.value(self.display)

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """Where the picture is, for the displays that come for it."""
        if self.entity_description.key != "status" or self.display.hung.delivery != URL:
            return None
        try:
            return {"address": address(self.hass, self.display.path(fixed=True))}
        except DeliveryError:
            return {"address": self.display.path(fixed=True)}
