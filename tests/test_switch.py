"""Tests for the force-relay switch entities."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import HomeAssistant

from custom_components.dual_switch_cover import DualSwitchCoverHub
from custom_components.dual_switch_cover.switch import ForceDownSwitch, ForceUpSwitch

from .conftest import SWITCH_DOWN, SWITCH_UP, hub


def _entry(hub: DualSwitchCoverHub) -> MagicMock:
    """Return a minimal config entry mock."""
    e = MagicMock()
    e.entry_id = hub.entry_id
    return e


def _make_hub_mocked(hass: HomeAssistant) -> DualSwitchCoverHub:
    """Create a hub with _async_switch mocked."""
    h = DualSwitchCoverHub(
        hass=hass,
        entry_id="sw_test",
        name="T",
        switch_up_id=SWITCH_UP,
        switch_down_id=SWITCH_DOWN,
        up_time=10.0,
        down_time=10.0,
        startup_delay=0.0,
    )
    h._async_switch = AsyncMock()
    return h


# ── ForceUpSwitch ─────────────────────────────────────────────────────────────


async def test_force_up_switch_off_by_default(hub: DualSwitchCoverHub) -> None:
    """Force-up switch is OFF when hub is idle."""
    sw = ForceUpSwitch(hub, _entry(hub))
    assert sw.is_on is False


async def test_force_up_switch_on_after_force(hass: HomeAssistant) -> None:
    """Force-up switch is ON after turn_on."""
    hub = _make_hub_mocked(hass)
    sw = ForceUpSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    assert sw.is_on is True


async def test_force_up_switch_off_after_stop(hass: HomeAssistant) -> None:
    """Force-up switch is OFF after turn_off."""
    hub = _make_hub_mocked(hass)
    sw = ForceUpSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    await sw.async_turn_off()
    assert sw.is_on is False


async def test_force_up_turn_on_activates_relay(hass: HomeAssistant) -> None:
    """Turning on force-up switch activates the up relay."""
    hub = _make_hub_mocked(hass)
    sw = ForceUpSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    hub._async_switch.assert_any_call(SWITCH_UP, True)


async def test_force_up_turn_off_cuts_relay(hass: HomeAssistant) -> None:
    """Turning off force-up switch cuts the up relay."""
    hub = _make_hub_mocked(hass)
    sw = ForceUpSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    hub._async_switch.reset_mock()

    await sw.async_turn_off()
    hub._async_switch.assert_called_once_with(SWITCH_UP, False)


async def test_force_up_interlock_cuts_down_relay(hass: HomeAssistant) -> None:
    """Turning on force-up also cuts the down relay (safety interlock)."""
    hub = _make_hub_mocked(hass)
    sw = ForceUpSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    hub._async_switch.assert_any_call(SWITCH_DOWN, False)


# ── ForceDownSwitch ───────────────────────────────────────────────────────────


async def test_force_down_switch_off_by_default(hub: DualSwitchCoverHub) -> None:
    """Force-down switch is OFF when hub is idle."""
    sw = ForceDownSwitch(hub, _entry(hub))
    assert sw.is_on is False


async def test_force_down_switch_on_after_force(hass: HomeAssistant) -> None:
    """Force-down switch is ON after turn_on."""
    hub = _make_hub_mocked(hass)
    sw = ForceDownSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    assert sw.is_on is True


async def test_force_down_switch_off_after_stop(hass: HomeAssistant) -> None:
    """Force-down switch is OFF after turn_off."""
    hub = _make_hub_mocked(hass)
    sw = ForceDownSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    await sw.async_turn_off()
    assert sw.is_on is False


async def test_force_down_turn_on_activates_relay(hass: HomeAssistant) -> None:
    """Turning on force-down switch activates the down relay."""
    hub = _make_hub_mocked(hass)
    sw = ForceDownSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    hub._async_switch.assert_any_call(SWITCH_DOWN, True)


async def test_force_down_turn_off_cuts_relay(hass: HomeAssistant) -> None:
    """Turning off force-down switch cuts the down relay."""
    hub = _make_hub_mocked(hass)
    sw = ForceDownSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    hub._async_switch.reset_mock()

    await sw.async_turn_off()
    hub._async_switch.assert_called_once_with(SWITCH_DOWN, False)


async def test_force_down_interlock_cuts_up_relay(hass: HomeAssistant) -> None:
    """Turning on force-down also cuts the up relay (safety interlock)."""
    hub = _make_hub_mocked(hass)
    sw = ForceDownSwitch(hub, _entry(hub))
    await sw.async_turn_on()
    hub._async_switch.assert_any_call(SWITCH_UP, False)


# ── Mutual exclusion ──────────────────────────────────────────────────────────


async def test_force_up_disables_force_down(hass: HomeAssistant) -> None:
    """Activating force-up deactivates force-down."""
    hub = _make_hub_mocked(hass)
    down = ForceDownSwitch(hub, _entry(hub))
    up = ForceUpSwitch(hub, _entry(hub))

    await down.async_turn_on()
    assert down.is_on

    await up.async_turn_on()
    assert up.is_on
    assert not down.is_on


async def test_force_down_disables_force_up(hass: HomeAssistant) -> None:
    """Activating force-down deactivates force-up."""
    hub = _make_hub_mocked(hass)
    up = ForceUpSwitch(hub, _entry(hub))
    down = ForceDownSwitch(hub, _entry(hub))

    await up.async_turn_on()
    assert up.is_on

    await down.async_turn_on()
    assert down.is_on
    assert not up.is_on
