"""Unit tests for DualSwitchCoverHub."""

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.dual_switch_cover import DualSwitchCoverHub

from .conftest import SWITCH_DOWN, SWITCH_UP


def _make_hub(hass: HomeAssistant, **kwargs) -> DualSwitchCoverHub:
    """Create a hub with _async_switch mocked and sensible defaults."""
    h = DualSwitchCoverHub(
        hass=hass,
        entry_id="t",
        name="T",
        switch_up_id=SWITCH_UP,
        switch_down_id=SWITCH_DOWN,
        up_time=kwargs.pop("up_time", 10.0),
        down_time=kwargs.pop("down_time", 10.0),
        startup_delay=kwargs.pop("startup_delay", 0.0),
        **kwargs,
    )
    h._async_switch = AsyncMock()
    return h


# ── Initial state ─────────────────────────────────────────────────────────────


async def test_initial_state(hub: DualSwitchCoverHub) -> None:
    """Hub starts at position 0, idle, no force active."""
    assert hub.current_position == 0
    assert not hub.is_moving
    assert not hub.is_opening
    assert not hub.is_closing
    assert not hub.force_up_active
    assert not hub.force_down_active


# ── Listener management ───────────────────────────────────────────────────────


async def test_listener_add_remove(hub: DualSwitchCoverHub) -> None:
    """Listeners are called on notify and removed cleanly."""
    calls: list[int] = []
    cb = lambda: calls.append(1)  # noqa: E731

    hub.add_listener(cb)
    hub.notify()
    assert calls == [1]

    hub.remove_listener(cb)
    hub.notify()
    assert calls == [1]


async def test_remove_unknown_listener(hub: DualSwitchCoverHub) -> None:
    """Removing a listener that was never added does not raise."""
    hub.remove_listener(lambda: None)


async def test_notify_multiple_listeners(hub: DualSwitchCoverHub) -> None:
    """All registered listeners are called on notify."""
    results: list[int] = []
    hub.add_listener(lambda: results.append(1))
    hub.add_listener(lambda: results.append(2))
    hub.notify()
    assert results == [1, 2]


# ── set_position ──────────────────────────────────────────────────────────────


async def test_set_position_clamps(hub: DualSwitchCoverHub) -> None:
    """set_position clamps values to 0–100 and notifies."""
    notified: list[bool] = []
    hub.add_listener(lambda: notified.append(True))

    hub.set_position(150.0)
    assert hub.current_position == 100
    assert notified

    hub.set_position(-10.0)
    assert hub.current_position == 0


async def test_set_position_no_movement(hub: DualSwitchCoverHub, mock_switch_call: AsyncMock) -> None:
    """set_position never calls any switch service."""
    hub.set_position(50.0)
    mock_switch_call.assert_not_called()


# ── async_move_to_position ────────────────────────────────────────────────────


async def test_move_up_activates_up_relay(hass: HomeAssistant) -> None:
    """Moving upward turns on switch_up and turns off switch_down."""
    hub = _make_hub(hass)
    await hub.async_move_to_position(100.0)

    assert hub.is_opening
    assert hub.is_moving
    assert not hub.is_closing
    hub._async_switch.assert_any_call(SWITCH_DOWN, False)
    hub._async_switch.assert_any_call(SWITCH_UP, True)

    await hub.async_stop()
    await hass.async_block_till_done()


async def test_move_down_activates_down_relay(hass: HomeAssistant) -> None:
    """Moving downward turns on switch_down and turns off switch_up."""
    hub = _make_hub(hass)
    hub.set_position(100.0)
    await hub.async_move_to_position(0.0)

    assert hub.is_closing
    assert not hub.is_opening
    hub._async_switch.assert_any_call(SWITCH_UP, False)
    hub._async_switch.assert_any_call(SWITCH_DOWN, True)

    await hub.async_stop()
    await hass.async_block_till_done()


async def test_move_noop_when_already_there(hass: HomeAssistant) -> None:
    """Move to current position is a no-op."""
    hub = _make_hub(hass)
    hub.set_position(50.0)
    await hub.async_move_to_position(50.0)

    assert not hub.is_moving
    hub._async_switch.assert_not_called()


async def test_move_clamps_target(hass: HomeAssistant) -> None:
    """Targets outside 0–100 are clamped."""
    hub = _make_hub(hass)
    await hub.async_move_to_position(200.0)
    assert hub._target_position == 100.0
    await hub.async_stop()
    await hass.async_block_till_done()

    hub.set_position(50.0)
    await hub.async_move_to_position(-50.0)
    assert hub._target_position == 0.0
    await hub.async_stop()
    await hass.async_block_till_done()


# ── async_stop ────────────────────────────────────────────────────────────────


async def test_stop_cuts_relays_during_managed_move(hass: HomeAssistant) -> None:
    """Stop during managed movement cuts both relays."""
    hub = _make_hub(hass)
    await hub.async_move_to_position(100.0)
    hub._async_switch.reset_mock()

    await hub.async_stop()
    await hass.async_block_till_done()

    assert not hub.is_moving
    assert not hub.is_opening
    hub._async_switch.assert_any_call(SWITCH_UP, False)
    hub._async_switch.assert_any_call(SWITCH_DOWN, False)


async def test_stop_cuts_relays_during_force(hass: HomeAssistant) -> None:
    """Stop during force-up mode cuts both relays."""
    hub = _make_hub(hass)
    await hub.async_force_up()
    hub._async_switch.reset_mock()

    await hub.async_stop()
    await hass.async_block_till_done()

    assert not hub.force_up_active
    assert not hub.is_opening
    hub._async_switch.assert_any_call(SWITCH_UP, False)
    hub._async_switch.assert_any_call(SWITCH_DOWN, False)


async def test_stop_noop_when_idle(hass: HomeAssistant) -> None:
    """Stop when already idle makes no service calls."""
    hub = _make_hub(hass)
    await hub.async_stop()
    hub._async_switch.assert_not_called()


# ── async_force_up / async_force_down ─────────────────────────────────────────


async def test_force_up_activates_relay(hass: HomeAssistant) -> None:
    """force_up turns on switch_up and sets force_up_active."""
    hub = _make_hub(hass)
    await hub.async_force_up()

    assert hub.force_up_active
    assert not hub.force_down_active
    assert hub.is_opening
    assert not hub.is_moving
    hub._async_switch.assert_any_call(SWITCH_UP, True)


async def test_force_down_activates_relay(hass: HomeAssistant) -> None:
    """force_down turns on switch_down and sets force_down_active."""
    hub = _make_hub(hass)
    await hub.async_force_down()

    assert hub.force_down_active
    assert not hub.force_up_active
    assert hub.is_closing
    assert not hub.is_moving
    hub._async_switch.assert_any_call(SWITCH_DOWN, True)


async def test_force_up_cancels_force_down(hass: HomeAssistant) -> None:
    """Activating force_up while force_down is active deactivates force_down."""
    hub = _make_hub(hass)
    await hub.async_force_down()
    await hub.async_force_up()

    assert hub.force_up_active
    assert not hub.force_down_active


async def test_force_down_cancels_force_up(hass: HomeAssistant) -> None:
    """Activating force_down while force_up is active deactivates force_up."""
    hub = _make_hub(hass)
    await hub.async_force_up()
    await hub.async_force_down()

    assert hub.force_down_active
    assert not hub.force_up_active


async def test_force_up_cancels_managed_movement(hass: HomeAssistant) -> None:
    """force_up cancels any managed movement already in progress."""
    hub = _make_hub(hass)
    await hub.async_move_to_position(100.0)
    assert hub.is_moving

    await hub.async_force_up()
    await hass.async_block_till_done()

    assert not hub.is_moving
    assert hub.force_up_active


# ── async_stop_force_up / async_stop_force_down ───────────────────────────────


async def test_stop_force_up_cuts_relay(hass: HomeAssistant) -> None:
    """stop_force_up turns off switch_up and clears force_up_active."""
    hub = _make_hub(hass)
    await hub.async_force_up()
    hub._async_switch.reset_mock()

    await hub.async_stop_force_up()

    assert not hub.force_up_active
    assert not hub.is_opening
    hub._async_switch.assert_called_once_with(SWITCH_UP, False)


async def test_stop_force_down_cuts_relay(hass: HomeAssistant) -> None:
    """stop_force_down turns off switch_down and clears force_down_active."""
    hub = _make_hub(hass)
    await hub.async_force_down()
    hub._async_switch.reset_mock()

    await hub.async_stop_force_down()

    assert not hub.force_down_active
    assert not hub.is_closing
    hub._async_switch.assert_called_once_with(SWITCH_DOWN, False)


# ── Position tracking during managed movement ─────────────────────────────────


async def test_position_unchanged_during_startup_delay(hass: HomeAssistant) -> None:
    """Position does not move during the startup delay window."""
    hub = _make_hub(hass, startup_delay=2.0)
    hub.set_position(0.0)
    await hub.async_move_to_position(100.0)

    fake_start = hub._movement_start_time
    with patch.object(dt_util, "utcnow", return_value=fake_start + timedelta(seconds=1)):
        assert hub.current_position == 0

    await hub.async_stop()
    await hass.async_block_till_done()


async def test_position_interpolates_after_startup_delay(hass: HomeAssistant) -> None:
    """Position interpolates linearly after startup delay has passed."""
    hub = _make_hub(hass, up_time=10.0, startup_delay=0.0)
    hub.set_position(0.0)
    await hub.async_move_to_position(100.0)

    fake_start = hub._movement_start_time
    with patch.object(dt_util, "utcnow", return_value=fake_start + timedelta(seconds=5)):
        assert hub.current_position == 50

    await hub.async_stop()
    await hass.async_block_till_done()


async def test_position_capped_at_target(hass: HomeAssistant) -> None:
    """Interpolated position never exceeds the target."""
    hub = _make_hub(hass, up_time=10.0, startup_delay=0.0)
    hub.set_position(0.0)
    await hub.async_move_to_position(50.0)

    fake_start = hub._movement_start_time
    with patch.object(dt_util, "utcnow", return_value=fake_start + timedelta(seconds=100)):
        assert hub.current_position == 50

    await hub.async_stop()
    await hass.async_block_till_done()


# ── Travel time proportionality ───────────────────────────────────────────────


async def test_partial_move_schedules_timer(hass: HomeAssistant) -> None:
    """Partial move schedules both a stop timer and a refresh timer."""
    hub = _make_hub(hass, up_time=20.0)
    hub.set_position(0.0)
    await hub.async_move_to_position(50.0)

    assert hub._stop_unsub is not None
    assert hub._update_unsub is not None

    await hub.async_stop()
    await hass.async_block_till_done()


# ── Position persistence ──────────────────────────────────────────────────────


async def test_hub_restores_position_from_constructor(hass: HomeAssistant) -> None:
    """Hub starts at the position passed at construction (restored from options)."""
    hub = _make_hub(hass, position=73.0)
    assert hub.current_position == 73


async def test_set_position_saves_to_entry_options(hass: HomeAssistant) -> None:
    """set_position persists the new value to config entry options."""
    from unittest.mock import MagicMock, patch

    mock_entry = MagicMock()
    mock_entry.options = {"up_time": 30.0}

    with (
        patch.object(hass.config_entries, "async_get_entry", return_value=mock_entry),
        patch.object(hass.config_entries, "async_update_entry") as mock_update,
    ):
        hub = _make_hub(hass)
        hub.set_position(42.0)

    mock_update.assert_called_once()
    saved_options = mock_update.call_args[1]["options"]
    assert saved_options["position"] == 42.0
    # Existing options keys must be preserved
    assert saved_options["up_time"] == 30.0


async def test_stop_saves_position_to_entry_options(hass: HomeAssistant) -> None:
    """Position is persisted when a managed movement ends (timer or manual stop)."""
    from unittest.mock import MagicMock, patch

    mock_entry = MagicMock()
    mock_entry.options = {}

    hub = _make_hub(hass, up_time=10.0)
    hub.set_position(0.0)

    with (
        patch.object(hass.config_entries, "async_get_entry", return_value=mock_entry),
        patch.object(hass.config_entries, "async_update_entry") as mock_update,
    ):
        await hub.async_move_to_position(100.0)
        await hub.async_stop()
        await hass.async_block_till_done()

    assert mock_update.called
    saved_position = mock_update.call_args[1]["options"]["position"]
    # Position was stopped mid-travel; it must be between 0 and 100
    assert 0.0 <= saved_position <= 100.0


async def test_no_save_on_idle_stop(hass: HomeAssistant) -> None:
    """Calling stop when already idle does not persist anything."""
    from unittest.mock import patch

    with patch.object(hass.config_entries, "async_update_entry") as mock_update:
        hub = _make_hub(hass)
        await hub.async_stop()  # already idle → early return

    mock_update.assert_not_called()
