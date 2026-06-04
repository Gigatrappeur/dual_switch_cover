"""Number entities for Dual Switch Cover.

Entities created:
  - Position (0–100 %)        real-time display / manual recalibration
  - Temps de montée (s)       read/write  →  persisted in options
  - Temps de descente (s)     read/write  →  persisted in options
  - Délai de démarrage (s)    read/write  →  persisted in options
"""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DualSwitchCoverHub
from .const import DOMAIN, OPT_DOWN_TIME, OPT_STARTUP_DELAY, OPT_UP_TIME


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up number entities for a config entry."""
    hub: DualSwitchCoverHub = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            CoverPositionNumber(hub, entry),
            CoverTimeNumber(hub, entry, "up_time",   "Temps de montée",   OPT_UP_TIME,   1.0, 300.0),
            CoverTimeNumber(hub, entry, "down_time", "Temps de descente", OPT_DOWN_TIME, 1.0, 300.0),
            CoverStartupDelayNumber(hub, entry),
        ]
    )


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

    def _save_option(self, key: str, value: float) -> None:
        """Persist *value* in config entry options so it survives restarts."""
        options = dict(self._entry.options)
        options[key] = value
        self.hass.config_entries.async_update_entry(self._entry, options=options)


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


# ── Generic time number (up / down) ──────────────────────────────────────────


class CoverTimeNumber(_CoverNumberBase):
    """Box input for a travel-time parameter stored in the hub and persisted in options."""

    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_mode = NumberMode.BOX
    _attr_icon = "mdi:timer-outline"

    def __init__(
        self,
        hub: DualSwitchCoverHub,
        entry: ConfigEntry,
        attr: str,
        name: str,
        opt_key: str,
        min_val: float,
        max_val: float,
    ) -> None:
        """Initialise a time number for the given hub attribute."""
        super().__init__(hub, entry)
        self._attr = attr
        self._opt_key = opt_key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{attr}"
        self._attr_native_min_value = min_val
        self._attr_native_max_value = max_val
        self._attr_native_step = 0.5

    @property
    def native_value(self) -> float:
        """Return the current value of the hub attribute."""
        return float(getattr(self._hub, self._attr))

    async def async_set_native_value(self, value: float) -> None:
        """Update the hub attribute and persist it in the config entry options."""
        setattr(self._hub, self._attr, value)
        self._save_option(self._opt_key, value)
        self.async_write_ha_state()


# ── Startup delay ─────────────────────────────────────────────────────────────


class CoverStartupDelayNumber(_CoverNumberBase):
    """Incompressible motor spin-up delay before position interpolation starts."""

    _attr_name = "Délai de démarrage"
    _attr_native_min_value = 0.0
    _attr_native_max_value = 10.0
    _attr_native_step = 0.1
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_mode = NumberMode.BOX
    _attr_icon = "mdi:timer-sand"

    def __init__(self, hub: DualSwitchCoverHub, entry: ConfigEntry) -> None:
        """Initialise the startup delay number entity."""
        super().__init__(hub, entry)
        self._attr_unique_id = f"{entry.entry_id}_startup_delay"

    @property
    def native_value(self) -> float:
        """Return the current startup delay."""
        return self._hub.startup_delay

    async def async_set_native_value(self, value: float) -> None:
        """Update the startup delay in the hub and persist it in options."""
        self._hub.startup_delay = value
        self._save_option(OPT_STARTUP_DELAY, value)
        self.async_write_ha_state()
