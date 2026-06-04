"""Switch entities for Dual Switch Cover.

Two toggle switches:
  - Forcer la montée   → ON  : activates switch_up  (raw relay, no tracking)
                         OFF : cuts switch_up
  - Forcer la descente → ON  : activates switch_down (raw relay, no tracking)
                         OFF : cuts switch_down

Turning ON one switch automatically turns OFF the other (safety interlock).
The switches mirror the actual relay state so that an external stop keeps them
in sync.
"""

from homeassistant.components.switch import SwitchEntity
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
    """Set up force-relay switch entities for a config entry."""
    hub: DualSwitchCoverHub = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ForceUpSwitch(hub, entry),
            ForceDownSwitch(hub, entry),
        ]
    )


class _ForceSwitch(SwitchEntity):
    """Base class for a force-relay toggle."""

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


class ForceUpSwitch(_ForceSwitch):
    """Toggle that directly drives the up relay with no position tracking."""

    _attr_name = "Forcer la montée"
    _attr_icon = "mdi:arrow-up-bold-box"

    def __init__(self, hub: DualSwitchCoverHub, entry: ConfigEntry) -> None:
        """Initialise the force-up switch entity."""
        super().__init__(hub, entry)
        self._attr_unique_id = f"{entry.entry_id}_force_up"

    @property
    def is_on(self) -> bool:
        """Return True when the up relay is currently forced on."""
        return self._hub.force_up_active

    async def async_turn_on(self, **kwargs) -> None:
        """Activate the up relay directly."""
        await self._hub.async_force_up()

    async def async_turn_off(self, **kwargs) -> None:
        """Cut the up relay."""
        await self._hub.async_stop_force_up()


class ForceDownSwitch(_ForceSwitch):
    """Toggle that directly drives the down relay with no position tracking."""

    _attr_name = "Forcer la descente"
    _attr_icon = "mdi:arrow-down-bold-box"

    def __init__(self, hub: DualSwitchCoverHub, entry: ConfigEntry) -> None:
        """Initialise the force-down switch entity."""
        super().__init__(hub, entry)
        self._attr_unique_id = f"{entry.entry_id}_force_down"

    @property
    def is_on(self) -> bool:
        """Return True when the down relay is currently forced on."""
        return self._hub.force_down_active

    async def async_turn_on(self, **kwargs) -> None:
        """Activate the down relay directly."""
        await self._hub.async_force_down()

    async def async_turn_off(self, **kwargs) -> None:
        """Cut the down relay."""
        await self._hub.async_stop_force_down()
