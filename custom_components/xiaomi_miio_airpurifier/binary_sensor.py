"""Binary sensors of the Xiaomi Smart Dehumidifier Lite, set up by its humidifier platform."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import CONF_HOST

from .dehumidifier_lite import DATA_KEY, DehumidifierLiteEntity, Fault


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Set up the binary sensors of a dehumidifier the humidifier platform discovered."""
    if discovery_info is None:
        return

    coordinator = hass.data[DATA_KEY][discovery_info[CONF_HOST]]
    async_add_entities([DehumidifierLiteWaterFullSensor(coordinator)])


class DehumidifierLiteWaterFullSensor(DehumidifierLiteEntity, BinarySensorEntity):
    """On while the water bucket is full and the device has stopped drying."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:cup-water"

    def __init__(self, coordinator):
        """Initialize the binary sensor."""
        super().__init__(coordinator, "water_full", "Water Full")

    @property
    def is_on(self) -> bool | None:
        """Return true when the bucket is full."""
        fault = self._value("fault")
        if fault is None:
            return None
        return fault == Fault.WaterFull
