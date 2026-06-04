"""Tests for the cover entity."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.cover import CoverDeviceClass, CoverEntityFeature
from homeassistant.core import HomeAssistant

from custom_components.dual_switch_cover import DualSwitchCoverHub
from custom_components.dual_switch_cover.cover import DualSwitchCover

from .conftest import SWITCH_DOWN, SWITCH_UP, hub, mock_switch_call


def _make_cover(hub: DualSwitchCoverHub) -> DualSwitchCover:
    """Instantiate a cover entity without a real config entry."""
    from unittest.mock import MagicMock

    entry = MagicMock()
    entry.entry_id = hub.entry_id
    return DualSwitchCover(hub, entry)


async def test_cover_device_class(hub: DualSwitchCoverHub) -> None:
    """Cover device class is SHUTTER."""
    cover = _make_cover(hub)
    assert cover.device_class == CoverDeviceClass.SHUTTER


async def test_cover_supported_features(hub: DualSwitchCoverHub) -> None:
    """Cover supports open, close, stop, and set_position."""
    cover = _make_cover(hub)
    assert cover.supported_features & CoverEntityFeature.OPEN
    assert cover.supported_features & CoverEntityFeature.CLOSE
    assert cover.supported_features & CoverEntityFeature.STOP
    assert cover.supported_features & CoverEntityFeature.SET_POSITION


async def test_cover_is_closed_at_zero(hub: DualSwitchCoverHub) -> None:
    """Cover reports is_closed=True when position is 0."""
    hub.set_position(0.0)
    cover = _make_cover(hub)
    assert cover.is_closed is True


async def test_cover_not_closed_above_zero(hub: DualSwitchCoverHub) -> None:
    """Cover reports is_closed=False when position > 0."""
    hub.set_position(50.0)
    cover = _make_cover(hub)
    assert cover.is_closed is False


async def test_cover_position_delegates_to_hub(hub: DualSwitchCoverHub) -> None:
    """current_cover_position mirrors hub.current_position."""
    hub.set_position(42.0)
    cover = _make_cover(hub)
    assert cover.current_cover_position == 42


async def test_cover_open_calls_move_to_100(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """async_open_cover moves to 100 via managed movement."""
    cover = _make_cover(hub)
    await cover.async_open_cover()

    assert hub.is_opening
    assert hub.is_moving
    await hub.async_stop()


async def test_cover_close_calls_move_to_0(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """async_close_cover moves to 0 via managed movement."""
    hub.set_position(100.0)
    cover = _make_cover(hub)
    await cover.async_close_cover()

    assert hub.is_closing
    assert hub.is_moving
    await hub.async_stop()


async def test_cover_stop_delegates_to_hub(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """async_stop_cover stops movement and cuts relays."""
    await hub.async_move_to_position(100.0)
    cover = _make_cover(hub)
    await cover.async_stop_cover()

    assert not hub.is_moving
    assert not hub.is_opening


async def test_cover_set_position_delegates(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """async_set_cover_position triggers managed movement."""
    cover = _make_cover(hub)
    await cover.async_set_cover_position(position=75)

    assert hub.is_moving
    assert hub._target_position == 75.0
    await hub.async_stop()


async def test_cover_is_opening_during_managed_up(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """Cover entity reports is_opening during upward managed movement."""
    cover = _make_cover(hub)
    await cover.async_open_cover()

    assert cover.is_opening
    assert not cover.is_closing
    await hub.async_stop()


async def test_cover_is_closing_during_managed_down(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """Cover entity reports is_closing during downward managed movement."""
    hub.set_position(100.0)
    cover = _make_cover(hub)
    await cover.async_close_cover()

    assert cover.is_closing
    assert not cover.is_opening
    await hub.async_stop()


async def test_cover_is_opening_during_force_up(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """Cover entity reports is_opening when force_up switch is ON."""
    cover = _make_cover(hub)
    await hub.async_force_up()

    assert cover.is_opening
    assert not cover.is_closing


async def test_cover_is_closing_during_force_down(
    hub: DualSwitchCoverHub, mock_switch_call: AsyncMock
) -> None:
    """Cover entity reports is_closing when force_down switch is ON."""
    cover = _make_cover(hub)
    await hub.async_force_down()

    assert cover.is_closing
    assert not cover.is_opening
