"""Tests for the number entities."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.components.number import NumberMode
from homeassistant.core import HomeAssistant

from custom_components.dual_switch_cover import DualSwitchCoverHub
from custom_components.dual_switch_cover.number import (
    CoverPositionNumber,
    CoverStartupDelayNumber,
    CoverTimeNumber,
)
from custom_components.dual_switch_cover.const import OPT_DOWN_TIME, OPT_UP_TIME

from .conftest import SWITCH_DOWN, SWITCH_UP, hub, mock_switch_call


def _entry(hub: DualSwitchCoverHub) -> MagicMock:
    """Return a minimal config entry mock."""
    e = MagicMock()
    e.entry_id = hub.entry_id
    e.options = {}
    return e


def _num_with_entity_id(num) -> None:
    """Assign a fake entity_id so async_write_ha_state does not raise."""
    num.entity_id = f"number.test_{num.__class__.__name__.lower()}"


# ── CoverPositionNumber ───────────────────────────────────────────────────────


async def test_position_number_reflects_hub(hub: DualSwitchCoverHub) -> None:
    """Position number native_value mirrors hub.current_position."""
    hub.set_position(37.0)
    num = CoverPositionNumber(hub, _entry(hub))
    assert num.native_value == 37.0


async def test_position_number_is_slider(hub: DualSwitchCoverHub) -> None:
    """Position number uses slider mode."""
    num = CoverPositionNumber(hub, _entry(hub))
    assert num.mode == NumberMode.SLIDER


async def test_position_set_recalibrates_without_movement(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """Setting position number recalibrates hub position, no relay toggled."""
    entry = _entry(hub)
    num = CoverPositionNumber(hub, entry)
    await num.async_set_native_value(65.0)

    assert hub.current_position == 65
    assert not hub.is_moving
    mock_switch_call.assert_not_called()


async def test_position_set_clamps_via_hub(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """Values outside 0–100 are clamped by set_position."""
    num = CoverPositionNumber(hub, _entry(hub))
    await num.async_set_native_value(200.0)
    assert hub.current_position == 100


# ── CoverTimeNumber ───────────────────────────────────────────────────────────


async def test_up_time_number_reads_hub(hub: DualSwitchCoverHub) -> None:
    """Up time number reflects hub.up_time."""
    hub.up_time = 25.0
    num = CoverTimeNumber(hub, _entry(hub), "up_time", "Montée", OPT_UP_TIME, 1.0, 300.0)
    assert num.native_value == 25.0


async def test_up_time_number_updates_hub(hub: DualSwitchCoverHub) -> None:
    """Setting up time updates hub.up_time and persists in options."""
    entry = _entry(hub)
    num = CoverTimeNumber(hub, entry, "up_time", "Montée", OPT_UP_TIME, 1.0, 300.0)
    _num_with_entity_id(num)
    num.hass = MagicMock()
    num.hass.config_entries.async_update_entry = MagicMock()

    with patch.object(num, "async_write_ha_state"):
        await num.async_set_native_value(45.0)

    assert hub.up_time == 45.0
    num.hass.config_entries.async_update_entry.assert_called_once()


async def test_down_time_number_updates_hub(hub: DualSwitchCoverHub) -> None:
    """Setting down time updates hub.down_time."""
    entry = _entry(hub)
    num = CoverTimeNumber(hub, entry, "down_time", "Descente", OPT_DOWN_TIME, 1.0, 300.0)
    num.hass = MagicMock()
    num.hass.config_entries.async_update_entry = MagicMock()

    with patch.object(num, "async_write_ha_state"):
        await num.async_set_native_value(15.0)
    assert hub.down_time == 15.0


async def test_time_number_is_box_mode(hub: DualSwitchCoverHub) -> None:
    """Travel time numbers use box mode."""
    num = CoverTimeNumber(hub, _entry(hub), "up_time", "Montée", OPT_UP_TIME, 1.0, 300.0)
    assert num.mode == NumberMode.BOX


# ── CoverStartupDelayNumber ───────────────────────────────────────────────────


async def test_startup_delay_reads_hub(hub: DualSwitchCoverHub) -> None:
    """Startup delay number reflects hub.startup_delay."""
    hub.startup_delay = 1.5
    num = CoverStartupDelayNumber(hub, _entry(hub))
    assert num.native_value == 1.5


async def test_startup_delay_updates_hub(hub: DualSwitchCoverHub) -> None:
    """Setting startup delay updates hub.startup_delay and persists in options."""
    entry = _entry(hub)
    num = CoverStartupDelayNumber(hub, entry)
    num.hass = MagicMock()
    num.hass.config_entries.async_update_entry = MagicMock()

    with patch.object(num, "async_write_ha_state"):
        await num.async_set_native_value(2.5)

    assert hub.startup_delay == 2.5
    num.hass.config_entries.async_update_entry.assert_called_once()


async def test_startup_delay_range(hub: DualSwitchCoverHub) -> None:
    """Startup delay has a 0–10 s range with 0.1 s steps."""
    num = CoverStartupDelayNumber(hub, _entry(hub))
    assert num.native_min_value == 0.0
    assert num.native_max_value == 10.0
    assert num.native_step == 0.1
