"""Tests for the number entities."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.components.number import NumberMode
from homeassistant.core import HomeAssistant

from custom_components.dual_switch_cover import DualSwitchCoverHub
from custom_components.dual_switch_cover.number import CoverPositionNumber

from .conftest import SWITCH_DOWN, SWITCH_UP, hub, mock_switch_call


def _entry(hub: DualSwitchCoverHub) -> MagicMock:
    """Return a minimal config entry mock."""
    e = MagicMock()
    e.entry_id = hub.entry_id
    e.options = {}
    return e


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
