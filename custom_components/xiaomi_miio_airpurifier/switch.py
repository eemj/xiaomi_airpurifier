"""Switches of the Xiaomi Smart Dehumidifier Lite, set up by its humidifier platform."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import CONF_HOST, EntityCategory

from .dehumidifier_lite import DATA_KEY, DehumidifierLiteEntity

# Mapped property, entity name suffix, icon
SWITCHES = (
    ("child_lock", "Child Lock", "mdi:lock"),
    ("led", "LED", "mdi:led-outline"),
    ("buzzer", "Buzzer", "mdi:volume-high"),
)


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Set up the switches of a dehumidifier the humidifier platform discovered."""
    if discovery_info is None:
        return

    coordinator = hass.data[DATA_KEY][discovery_info[CONF_HOST]]
    async_add_entities(
        DehumidifierLiteSwitch(coordinator, prop, name, icon)
        for prop, name, icon in SWITCHES
    )


class DehumidifierLiteSwitch(DehumidifierLiteEntity, SwitchEntity):
    """A boolean setting of the dehumidifier."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, prop: str, name: str, icon: str):
        """Initialize the switch for one mapped boolean property."""
        super().__init__(coordinator, prop, name)
        self._prop = prop
        self._attr_icon = icon

    @property
    def is_on(self) -> bool | None:
        """Return true if the setting is on."""
        return self._value(self._prop)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the setting on."""
        await self.coordinator.async_set_property(self._prop, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the setting off."""
        await self.coordinator.async_set_property(self._prop, False)
