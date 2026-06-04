"""Cover entity for Dual Switch Cover."""

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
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
    """Set up the cover entity for a config entry."""
    hub: DualSwitchCoverHub = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DualSwitchCover(hub, entry)])


class DualSwitchCover(CoverEntity):
    """Cover entity driven by two switches with time-based position tracking."""

    _attr_has_entity_name = True
    _attr_name = None  # entity name == device name
    _attr_device_class = CoverDeviceClass.SHUTTER
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(self, hub: DualSwitchCoverHub, entry: ConfigEntry) -> None:
        """Initialise the cover entity."""
        self._hub = hub
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_cover"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information used to group all entities under one device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._hub.entry_id)},
            name=self._hub.name,
            manufacturer="Custom Integration",
            model="Dual Switch Cover",
        )

    # ── State ─────────────────────────────────────────────────────────────────

    @property
    def is_closed(self) -> bool | None:
        """Return True when the cover is fully closed (position == 0)."""
        return self._hub.current_position == 0

    @property
    def is_opening(self) -> bool:
        """Return True when the cover is moving upward."""
        return self._hub.is_opening

    @property
    def is_closing(self) -> bool:
        """Return True when the cover is moving downward."""
        return self._hub.is_closing

    @property
    def current_cover_position(self) -> int | None:
        """Return the current cover position (0–100)."""
        return self._hub.current_position

    # ── Commands ──────────────────────────────────────────────────────────────

    async def async_open_cover(self, **kwargs) -> None:
        """Open the cover fully via timed managed movement."""
        await self._hub.async_move_to_position(100.0)

    async def async_close_cover(self, **kwargs) -> None:
        """Close the cover fully via timed managed movement."""
        await self._hub.async_move_to_position(0.0)

    async def async_stop_cover(self, **kwargs) -> None:
        """Stop any ongoing movement and cut both relays."""
        await self._hub.async_stop()

    async def async_set_cover_position(self, **kwargs) -> None:
        """Move the cover to the requested position using timed travel."""
        await self._hub.async_move_to_position(float(kwargs["position"]))

    # ── Hub subscription ──────────────────────────────────────────────────────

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
