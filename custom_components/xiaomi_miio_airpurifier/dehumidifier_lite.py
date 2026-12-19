"""Shared device, coordinator and entity base for the Xiaomi Smart Dehumidifier Lite."""

from datetime import timedelta
from enum import IntEnum
from functools import partial
import logging
from typing import Any

from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)
from miio import DeviceException, MiotDevice  # pylint: disable=import-error

_LOGGER = logging.getLogger(__name__)

DOMAIN = "xiaomi_miio_airpurifier"
DATA_KEY = "dehumidifier_lite.xiaomi_miio_airpurifier"

MODEL_DEHUMIDIFIER_LITE = "xiaomi.derh.lite"

# Verified against https://home.miot-spec.com/spec/xiaomi.derh.lite
MAPPING_DEHUMIDIFIER_LITE = {
    "power": {"siid": 2, "piid": 1},
    "fault": {"siid": 2, "piid": 2},
    "mode": {"siid": 2, "piid": 3},
    "target_humidity": {"siid": 2, "piid": 5},
    "humidity": {"siid": 3, "piid": 1},
    "temperature": {"siid": 3, "piid": 2},
    "buzzer": {"siid": 4, "piid": 1},
    "led": {"siid": 5, "piid": 1},
    "led_brightness": {"siid": 5, "piid": 2},
    "child_lock": {"siid": 6, "piid": 1},
    "delay_off": {"siid": 8, "piid": 1},
    "delay_off_time": {"siid": 8, "piid": 2},
    "delay_off_countdown": {"siid": 8, "piid": 3},
}

UPDATE_INTERVAL = timedelta(seconds=30)


class OperationMode(IntEnum):
    """Operation modes of the dehumidifier."""

    Smart = 0
    Sleep = 1
    ClothesDrying = 2


class LedBrightness(IntEnum):
    """Indicator light brightness levels."""

    Off = 0
    Dim = 1
    Bright = 2


class Fault(IntEnum):
    """Device fault codes."""

    NoFaults = 0
    WaterFull = 1
    TemperatureHumidityError = 2
    CopperPipeTemperatureError = 3
    CommunicationFailure = 4
    FilterClean = 5
    Defrost = 6
    MotorStuck = 7
    OverloadProtect = 8
    LackOfRefrigerant = 9


class DehumidifierLite(MiotDevice):
    """Xiaomi Smart Dehumidifier Lite."""

    _mappings = {MODEL_DEHUMIDIFIER_LITE: MAPPING_DEHUMIDIFIER_LITE}

    def status(self) -> dict[str, Any]:
        """Return the properties the device answered, keyed by mapping name."""
        return {
            prop["did"]: prop["value"]
            for prop in self.get_properties_for_mapping()
            if prop["code"] == 0
        }


class DehumidifierLiteCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the device once for the humidifier and its sibling entities."""

    def __init__(self, hass, device: DehumidifierLite, name: str, unique_id):
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=None,
            name=name,
            update_interval=UPDATE_INTERVAL,
        )
        self.device = device
        self.device_name = name
        self.device_unique_id = unique_id

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch state from the device."""
        try:
            return await self.hass.async_add_executor_job(self.device.status)
        except DeviceException as ex:
            raise UpdateFailed(f"Got exception while fetching the state: {ex}") from ex

    async def async_set_property(self, prop: str, value: Any) -> bool:
        """Write one mapped property and publish it to every listening entity."""
        try:
            result = await self.hass.async_add_executor_job(
                partial(self.device.set_property, prop, value)
            )
        except DeviceException as ex:
            _LOGGER.error("Setting %s of the miio device failed: %s", prop, ex)
            return False

        _LOGGER.debug("Response received from miio device: %s", result)
        if not all(item.get("code") == 0 for item in result):
            _LOGGER.error("Setting %s of the miio device failed: %s", prop, result)
            return False

        self.async_set_updated_data({**(self.data or {}), prop: value})
        return True


class DehumidifierLiteEntity(CoordinatorEntity[DehumidifierLiteCoordinator]):
    """Base for entities backed by the dehumidifier coordinator."""

    def __init__(
        self, coordinator: DehumidifierLiteCoordinator, key: str | None, name: str
    ):
        """Initialize the entity; key is None for the main humidifier entity."""
        super().__init__(coordinator)
        self._attr_name = (
            coordinator.device_name
            if key is None
            else f"{coordinator.device_name} {name}"
        )
        if coordinator.device_unique_id is not None:
            self._attr_unique_id = (
                coordinator.device_unique_id
                if key is None
                else f"{coordinator.device_unique_id}-{key}"
            )

    def _value(self, prop: str) -> Any:
        """Return the last polled value of a mapped property, None when unknown."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(prop)
