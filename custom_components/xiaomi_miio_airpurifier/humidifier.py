"""Support for Xiaomi Smart Dehumidifier Lite (MiOT protocol)."""

import logging
from typing import Any

from homeassistant.components.humidifier import (
    PLATFORM_SCHEMA,
    HumidifierDeviceClass,
    HumidifierEntity,
    HumidifierEntityFeature,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_TOKEN, Platform
from homeassistant.exceptions import PlatformNotReady
from homeassistant.helpers import discovery, entity_platform
import homeassistant.helpers.config_validation as cv
from miio import Device, DeviceException  # pylint: disable=import-error
import voluptuous as vol

from .dehumidifier_lite import (
    DATA_KEY,
    DOMAIN,
    MODEL_DEHUMIDIFIER_LITE,
    DehumidifierLite,
    DehumidifierLiteCoordinator,
    DehumidifierLiteEntity,
    LedBrightness,
    OperationMode,
)

_LOGGER = logging.getLogger(__name__)

DEFAULT_NAME = "Xiaomi Miio Device"

CONF_MODEL = "model"

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Required(CONF_HOST): cv.string,
        vol.Required(CONF_TOKEN): vol.All(cv.string, vol.Length(min=32, max=32)),
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): cv.string,
        vol.Optional(CONF_MODEL): vol.In([MODEL_DEHUMIDIFIER_LITE]),
    }
)

SIBLING_PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SWITCH)

MIN_TARGET_HUMIDITY = 40
MAX_TARGET_HUMIDITY = 70
MAX_DELAY_OFF_MINUTES = 720

ATTR_MODEL = "model"
ATTR_LED_BRIGHTNESS = "led_brightness"
ATTR_DELAY_OFF_COUNTDOWN = "delay_off_countdown"
ATTR_BRIGHTNESS = "brightness"

SERVICE_SET_LED_BRIGHTNESS = "humidifier_set_led_brightness"
SERVICE_SET_DELAY_OFF = "humidifier_set_delay_off"


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Set up the miio humidifier device and its sibling entities from config."""
    host = config[CONF_HOST]
    token = config[CONF_TOKEN]
    name = config[CONF_NAME]
    model = config.get(CONF_MODEL)

    _LOGGER.info("Initializing with host %s (token %s...)", host, token[:5])
    unique_id = None

    if model is None:
        try:
            miio_device = Device(host, token)
            device_info = await hass.async_add_executor_job(miio_device.info)
            model = device_info.model
            unique_id = f"{model}-{device_info.mac_address}"
            _LOGGER.info(
                "%s %s %s detected",
                model,
                device_info.firmware_version,
                device_info.hardware_version,
            )
        except DeviceException as ex:
            raise PlatformNotReady from ex

    if model != MODEL_DEHUMIDIFIER_LITE:
        _LOGGER.error(
            "Unsupported device found! Please create an issue at "
            "https://github.com/syssi/xiaomi_airpurifier/issues "
            "and provide the following data: %s",
            model,
        )
        return False

    coordinator = DehumidifierLiteCoordinator(
        hass, DehumidifierLite(host, token, model=model), name, unique_id
    )
    await coordinator.async_refresh()

    hass.data.setdefault(DATA_KEY, {})[host] = coordinator
    async_add_entities([XiaomiDehumidifierLite(coordinator)])

    for platform in SIBLING_PLATFORMS:
        hass.async_create_task(
            discovery.async_load_platform(hass, platform, DOMAIN, {CONF_HOST: host}, {})
        )

    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        SERVICE_SET_LED_BRIGHTNESS,
        {
            vol.Required(ATTR_BRIGHTNESS): vol.All(
                vol.Coerce(int), vol.In([level.value for level in LedBrightness])
            )
        },
        "async_set_led_brightness",
    )
    platform.async_register_entity_service(
        SERVICE_SET_DELAY_OFF,
        {
            vol.Required(ATTR_DELAY_OFF_COUNTDOWN): vol.All(
                vol.Coerce(int), vol.Range(min=0, max=MAX_DELAY_OFF_MINUTES)
            )
        },
        "async_set_delay_off",
    )
    return True


class XiaomiDehumidifierLite(DehumidifierLiteEntity, HumidifierEntity):
    """Representation of a Xiaomi Smart Dehumidifier Lite."""

    _attr_device_class = HumidifierDeviceClass.DEHUMIDIFIER
    _attr_supported_features = HumidifierEntityFeature.MODES
    _attr_available_modes = [mode.name for mode in OperationMode]
    _attr_min_humidity = MIN_TARGET_HUMIDITY
    _attr_max_humidity = MAX_TARGET_HUMIDITY
    _attr_target_humidity_step = 1

    def __init__(self, coordinator: DehumidifierLiteCoordinator):
        """Initialize the dehumidifier."""
        super().__init__(coordinator, None, coordinator.device_name)

    @property
    def is_on(self) -> bool | None:
        """Return true if the device is on."""
        return self._value("power")

    @property
    def mode(self) -> str | None:
        """Return the current operation mode."""
        mode = self._value("mode")
        if mode is None:
            return None
        return OperationMode(mode).name

    @property
    def target_humidity(self) -> float | None:
        """Return the target relative humidity."""
        return self._value("target_humidity")

    @property
    def current_humidity(self) -> float | None:
        """Return the measured relative humidity."""
        return self._value("humidity")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the extra state attributes of the device."""
        led_brightness = self._value("led_brightness")
        return {
            ATTR_MODEL: MODEL_DEHUMIDIFIER_LITE,
            ATTR_LED_BRIGHTNESS: (
                None if led_brightness is None else LedBrightness(led_brightness).name
            ),
            ATTR_DELAY_OFF_COUNTDOWN: self._value("delay_off_countdown"),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the device on."""
        await self.coordinator.async_set_property("power", True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the device off."""
        await self.coordinator.async_set_property("power", False)

    async def async_set_mode(self, mode: str) -> None:
        """Set the operation mode."""
        await self.coordinator.async_set_property("mode", OperationMode[mode].value)

    async def async_set_humidity(self, humidity: int) -> None:
        """Set the target relative humidity."""
        # Only Smart mode honours a user target: Sleep keeps its own fixed
        # target and Clothes Drying rejects the write.
        if self.mode != OperationMode.Smart.name:
            await self.async_set_mode(OperationMode.Smart.name)

        await self.coordinator.async_set_property("target_humidity", int(humidity))

    async def async_set_led_brightness(self, brightness: int) -> None:
        """Set the indicator light brightness."""
        await self.coordinator.async_set_property(
            "led_brightness", LedBrightness(brightness).value
        )

    async def async_set_delay_off(self, delay_off_countdown: int) -> None:
        """Schedule a power off in minutes; 0 cancels it."""
        # Writing a non-zero time arms the timer; clearing the switch cancels it.
        # The device updates the other timer properties itself, so re-read them.
        prop, value = (
            ("delay_off", False)
            if delay_off_countdown == 0
            else ("delay_off_time", delay_off_countdown)
        )
        if await self.coordinator.async_set_property(prop, value):
            await self.coordinator.async_request_refresh()
