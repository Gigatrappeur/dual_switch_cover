"""Number entities for Dual Switch Cover.

Entities created:
  - Position (0–100 %)        real-time display / manual recalibration

Note: Temps de montée, Temps de descente and Délai de démarrage are now
configuration parameters managed via the config/options flow, not entities.
"""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DualSwitchCoverHub
from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up number entities for a config entry."""
    hub: DualSwitchCoverHub = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([CoverPositionNumber(hub, entry)])


# ── Shared base ───────────────────────────────────────────────────────────────


class _CoverNumberBase(NumberEntity):
    """Shared base for all Dual Switch Cover number entities."""

    _attr_has_entity_name = True

    def __init__(self, hub: DualSwitchCoverHub, entry: ConfigEntry) -> None:
        """Initialise with a reference to the hub and the config entry."""
        self._hub = hub
        self._entry = entry

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information used to group all entities under one device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._hub.entry_id)},
            name=self._hub.name,
            manufacturer="Custom Integration",
            model="Dual Switch Cover",
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to hub updates when the entity is added."""
        self._hub.add_listener(self._on_hub_update)

    async def async_will_remove_from_hass(self) -> None:
        """Unsubscribe from hub updates when the entity is removed."""
        self._hub.remove_listener(self._on_hub_update)

    @callback
    def _on_hub_update(self) -> None:
        """Push a state update to Home Assistant when the hub notifies."""
        self.async_write_ha_state()


# ── Position (0–100 %) ────────────────────────────────────────────────────────


class CoverPositionNumber(_CoverNumberBase):
    """Slider showing the real-time cover position; writing recalibrates without moving."""

    _attr_name = "Position"
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "%"
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:blinds"

    def __init__(self, hub: DualSwitchCoverHub, entry: ConfigEntry) -> None:
        """Initialise the position number entity."""
        super().__init__(hub, entry)
        self._attr_unique_id = f"{entry.entry_id}_position"

    @property
    def native_value(self) -> float:
        """Return the current interpolated position."""
        return float(self._hub.current_position)

    async def async_set_native_value(self, value: float) -> None:
        """Recalibrate the known position without triggering any relay or movement."""
        self._hub.set_position(value)
