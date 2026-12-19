"""Sensors of the Xiaomi Smart Dehumidifier Lite, set up by its humidifier platform."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import CONF_HOST, PERCENTAGE, UnitOfTemperature

from .dehumidifier_lite import DATA_KEY, DehumidifierLiteEntity, Fault


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Set up the sensors of a dehumidifier the humidifier platform discovered."""
    if discovery_info is None:
        return

    coordinator = hass.data[DATA_KEY][discovery_info[CONF_HOST]]
    async_add_entities(
        [
            DehumidifierLiteTemperatureSensor(coordinator),
            DehumidifierLiteHumiditySensor(coordinator),
            DehumidifierLiteFaultSensor(coordinator),
        ]
    )


class DehumidifierLiteTemperatureSensor(DehumidifierLiteEntity, SensorEntity):
    """Air temperature measured by the dehumidifier."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator):
        """Initialize the sensor."""
        super().__init__(coordinator, "temperature", "Temperature")

    @property
    def native_value(self) -> float | None:
        """Return the temperature."""
        return self._value("temperature")


class DehumidifierLiteHumiditySensor(DehumidifierLiteEntity, SensorEntity):
    """Relative humidity measured by the dehumidifier."""

    _attr_device_class = SensorDeviceClass.HUMIDITY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, coordinator):
        """Initialize the sensor."""
        super().__init__(coordinator, "humidity", "Humidity")

    @property
    def native_value(self) -> int | None:
        """Return the relative humidity."""
        return self._value("humidity")


class DehumidifierLiteFaultSensor(DehumidifierLiteEntity, SensorEntity):
    """Fault the dehumidifier reports; NoFaults when healthy."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [fault.name for fault in Fault]
    _attr_icon = "mdi:alert-circle-outline"

    def __init__(self, coordinator):
        """Initialize the sensor."""
        super().__init__(coordinator, "fault", "Fault")

    @property
    def native_value(self) -> str | None:
        """Return the fault name."""
        fault = self._value("fault")
        if fault is None:
            return None
        return Fault(fault).name
