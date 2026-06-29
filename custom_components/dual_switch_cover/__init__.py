"""Dual Switch Cover integration."""

import asyncio
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import (
    CONF_SWITCH_DOWN,
    CONF_SWITCH_UP,
    DEFAULT_DOWN_TIME,
    DEFAULT_POSITION,
    DEFAULT_STARTUP_DELAY,
    DEFAULT_UP_TIME,
    DOMAIN,
    OPT_DOWN_TIME,
    OPT_POSITION,
    OPT_STARTUP_DELAY,
    OPT_UP_TIME,
)

PLATFORMS = [Platform.COVER, Platform.NUMBER, Platform.SWITCH]


# ── Entry setup / teardown ────────────────────────────────────────────────────


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Dual Switch Cover from a config entry."""
    hub = DualSwitchCoverHub(
        hass=hass,
        entry_id=entry.entry_id,
        name=entry.title,
        switch_up_id=entry.data[CONF_SWITCH_UP],
        switch_down_id=entry.data[CONF_SWITCH_DOWN],
        up_time=float(entry.options.get(OPT_UP_TIME, DEFAULT_UP_TIME)),
        down_time=float(entry.options.get(OPT_DOWN_TIME, DEFAULT_DOWN_TIME)),
        startup_delay=float(entry.options.get(OPT_STARTUP_DELAY, DEFAULT_STARTUP_DELAY)),
        position=float(entry.options.get(OPT_POSITION, DEFAULT_POSITION)),
    )

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = hub

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Sync hub with updated options without a full reload."""
    hub: DualSwitchCoverHub = hass.data[DOMAIN][entry.entry_id]
    hub.up_time = float(entry.options.get(OPT_UP_TIME, DEFAULT_UP_TIME))
    hub.down_time = float(entry.options.get(OPT_DOWN_TIME, DEFAULT_DOWN_TIME))
    hub.startup_delay = float(entry.options.get(OPT_STARTUP_DELAY, DEFAULT_STARTUP_DELAY))
    hub.notify()


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    hub: DualSwitchCoverHub = hass.data[DOMAIN][entry.entry_id]
    await hub.async_stop()

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok


# ── Hub ───────────────────────────────────────────────────────────────────────


class DualSwitchCoverHub:
    """Central hub that owns the cover state and drives both switches."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        name: str,
        switch_up_id: str,
        switch_down_id: str,
        up_time: float,
        down_time: float,
        startup_delay: float,
        position: float = 0.0,
    ) -> None:
        """Initialise the hub with its two relay entity IDs and travel times."""
        self.hass = hass
        self.entry_id = entry_id
        self.name = name
        self.switch_up_id = switch_up_id
        self.switch_down_id = switch_down_id

        # Configurable — written by config/options flow and persisted in options
        self.up_time: float = up_time
        self.down_time: float = down_time
        self.startup_delay: float = startup_delay

        # Internal state — position is restored from options on startup
        self._position: float = max(0.0, min(100.0, position))
        self._is_moving: bool = False
        self._direction: str | None = None
        self._force_up_active: bool = False
        self._force_down_active: bool = False
        self._movement_start_time = None
        self._movement_start_position: float = 0.0
        self._target_position: float = 0.0
        self._stop_unsub = None
        self._update_unsub = None
        self._listeners: list = []

    # ── Listener management ───────────────────────────────────────────────────

    def add_listener(self, callback) -> None:
        """Register a callback to be called on any state change."""
        self._listeners.append(callback)

    def remove_listener(self, callback) -> None:
        """Remove a previously registered callback."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def notify(self) -> None:
        """Notify all listeners of a state change.

        Calls listeners directly when already running on the event loop
        (zero extra latency), and falls back to call_soon_threadsafe when
        invoked from a worker thread.
        """
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None

        for cb in self._listeners:
            if running is self.hass.loop:
                cb()
            else:
                self.hass.loop.call_soon_threadsafe(cb)

    # ── Persistence ───────────────────────────────────────────────────────────

    def _save_position(self) -> None:
        """Persist the current position to config entry options.

        No-op when called in a test context where the entry does not exist.
        Uses async_update_entry (a @callback, always safe on the event loop).
        """
        entry = self.hass.config_entries.async_get_entry(self.entry_id)
        if entry is None:
            return
        self.hass.config_entries.async_update_entry(
            entry,
            options={**entry.options, OPT_POSITION: self._position},
        )

    # ── Computed state ────────────────────────────────────────────────────────

    @property
    def is_moving(self) -> bool:
        """Return True when a managed (timed) movement is in progress."""
        return self._is_moving

    @property
    def is_opening(self) -> bool:
        """Return True when the cover is moving upward (managed or forced)."""
        return (self._is_moving and self._direction == "up") or self._force_up_active

    @property
    def is_closing(self) -> bool:
        """Return True when the cover is moving downward (managed or forced)."""
        return (self._is_moving and self._direction == "down") or self._force_down_active

    @property
    def force_up_active(self) -> bool:
        """Return True when the up relay is currently forced on."""
        return self._force_up_active

    @property
    def force_down_active(self) -> bool:
        """Return True when the down relay is currently forced on."""
        return self._force_down_active

    @property
    def current_position(self) -> int:
        """Return the interpolated position (0–100) based on elapsed travel time."""
        if not self._is_moving or self._movement_start_time is None:
            return round(self._position)

        elapsed = (dt_util.utcnow() - self._movement_start_time).total_seconds()
        effective = max(0.0, elapsed - self.startup_delay)

        if self._direction == "up":
            total_t = self.up_time if self.up_time > 0 else 1.0
            delta = (effective / total_t) * 100.0
            pos = min(self._target_position, self._movement_start_position + delta)
        else:
            total_t = self.down_time if self.down_time > 0 else 1.0
            delta = (effective / total_t) * 100.0
            pos = max(self._target_position, self._movement_start_position - delta)

        return round(max(0.0, min(100.0, pos)))

    def set_position(self, value: float) -> None:
        """Recalibrate the known position without triggering any relay or movement."""
        self._position = max(0.0, min(100.0, value))
        self._save_position()
        self.notify()

    # ── Switch helpers ────────────────────────────────────────────────────────

    async def _async_switch(self, entity_id: str, on: bool) -> None:
        """Turn a switch entity on or off."""
        service = "turn_on" if on else "turn_off"
        await self.hass.services.async_call(
            "switch", service, {"entity_id": entity_id}, blocking=True
        )

    def _cancel_timers(self) -> None:
        """Cancel any pending auto-stop and periodic refresh timers."""
        if self._stop_unsub is not None:
            self._stop_unsub()
            self._stop_unsub = None
        if self._update_unsub is not None:
            self._update_unsub()
            self._update_unsub = None

    async def _async_cut_both(self) -> None:
        """Cut both relays simultaneously."""
        await asyncio.gather(
            self._async_switch(self.switch_up_id, False),
            self._async_switch(self.switch_down_id, False),
        )

    # ── Movement control ──────────────────────────────────────────────────────

    async def _async_cancel_movement(self, final_position: float | None = None) -> None:
        """Stop any ongoing movement, cut both relays, and clear all motion flags.

        No-ops immediately when the cover is already fully idle to avoid
        spurious service calls and state notifications.
        """
        nothing_active = (
            self._stop_unsub is None
            and self._update_unsub is None
            and not self._is_moving
            and not self._force_up_active
            and not self._force_down_active
        )
        if nothing_active:
            return

        self._cancel_timers()

        if self._is_moving:
            self._position = (
                final_position
                if final_position is not None
                else float(self.current_position)
            )
            self._is_moving = False
            self._direction = None
            self._movement_start_time = None

        self._force_up_active = False
        self._force_down_active = False
        await self._async_cut_both()
        self._save_position()
        self.notify()

    def _make_stop_callback(self, target: float):
        """Return a coroutine callback that finalises movement at *target*."""

        async def _on_timer(_now) -> None:
            """Fire when the calculated travel time has elapsed."""
            self._stop_unsub = None
            await self._async_cancel_movement(final_position=target)

        return _on_timer

    async def async_move_to_position(self, target: float) -> None:
        """Move the cover toward *target* (0–100). No-op if already there."""
        target = max(0.0, min(100.0, target))
        current = float(self.current_position)

        if abs(target - current) < 0.5:
            return

        await self._async_cancel_movement()

        going_up = target > current
        self._direction = "up" if going_up else "down"
        self._movement_start_position = current
        self._target_position = target

        if going_up:
            fraction = (target - current) / 100.0
            travel_time = fraction * self.up_time
            await self._async_switch(self.switch_down_id, False)
            await self._async_switch(self.switch_up_id, True)
        else:
            fraction = (current - target) / 100.0
            travel_time = fraction * self.down_time
            await self._async_switch(self.switch_up_id, False)
            await self._async_switch(self.switch_down_id, True)

        total_time = travel_time + self.startup_delay
        self._is_moving = True
        self._movement_start_time = dt_util.utcnow()

        self._update_unsub = async_track_time_interval(
            self.hass,
            lambda _: self.notify(),
            timedelta(seconds=1),
        )

        self._stop_unsub = async_call_later(
            self.hass,
            total_time,
            self._make_stop_callback(target),
        )

        self.notify()

    async def async_stop(self) -> None:
        """Stop the cover and cut both relays regardless of the current mode."""
        await self._async_cancel_movement()

    async def async_force_up(self) -> None:
        """Activate the up relay directly — no position tracking, no auto-stop."""
        self._cancel_timers()
        self._is_moving = False
        self._direction = None
        self._movement_start_time = None
        self._force_down_active = False
        self._force_up_active = True
        await self._async_switch(self.switch_down_id, False)
        await self._async_switch(self.switch_up_id, True)
        self.notify()

    async def async_stop_force_up(self) -> None:
        """Cut the up relay (force mode OFF)."""
        self._force_up_active = False
        await self._async_switch(self.switch_up_id, False)
        self.notify()

    async def async_force_down(self) -> None:
        """Activate the down relay directly — no position tracking, no auto-stop."""
        self._cancel_timers()
        self._is_moving = False
        self._direction = None
        self._movement_start_time = None
        self._force_up_active = False
        self._force_down_active = True
        await self._async_switch(self.switch_up_id, False)
        await self._async_switch(self.switch_down_id, True)
        self.notify()

    async def async_stop_force_down(self) -> None:
        """Cut the down relay (force mode OFF)."""
        self._force_down_active = False
        await self._async_switch(self.switch_down_id, False)
        self.notify()
