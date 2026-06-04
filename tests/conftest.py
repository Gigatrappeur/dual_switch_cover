"""Shared fixtures for Dual Switch Cover tests."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.dual_switch_cover import DualSwitchCoverHub
from custom_components.dual_switch_cover.const import DOMAIN

SWITCH_UP = "switch.relay_up"
SWITCH_DOWN = "switch.relay_down"


@pytest.fixture
def enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations for config flow tests."""
    return enable_custom_integrations


@pytest.fixture
def hub(hass: HomeAssistant) -> DualSwitchCoverHub:
    """Return a hub with patched _async_switch and default timings."""
    h = DualSwitchCoverHub(
        hass=hass,
        entry_id="test_entry",
        name="Volet Test",
        switch_up_id=SWITCH_UP,
        switch_down_id=SWITCH_DOWN,
        up_time=10.0,
        down_time=10.0,
        startup_delay=0.0,
    )
    hass.data.setdefault(DOMAIN, {})["test_entry"] = h
    return h


@pytest.fixture
def mock_switch_call(hub: DualSwitchCoverHub) -> AsyncMock:
    """Patch hub._async_switch so no real service is called.

    Returns the mock so tests can assert on calls.
    """
    mock = AsyncMock()
    with patch.object(hub, "_async_switch", mock):
        yield mock
