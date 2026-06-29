"""Tests for the config flow and options flow."""

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.dual_switch_cover.const import (
    CONF_SWITCH_DOWN,
    CONF_SWITCH_UP,
    DEFAULT_DOWN_TIME,
    DEFAULT_STARTUP_DELAY,
    DEFAULT_UP_TIME,
    DOMAIN,
    OPT_DOWN_TIME,
    OPT_STARTUP_DELAY,
    OPT_UP_TIME,
)

from .conftest import SWITCH_DOWN, SWITCH_UP

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")

# ── Helpers ───────────────────────────────────────────────────────────────────

_DEFAULT_TIMES = {
    OPT_UP_TIME: DEFAULT_UP_TIME,
    OPT_DOWN_TIME: DEFAULT_DOWN_TIME,
    OPT_STARTUP_DELAY: DEFAULT_STARTUP_DELAY,
}


# ── Config flow ───────────────────────────────────────────────────────────────


async def test_config_flow_shows_form(hass: HomeAssistant) -> None:
    """Initial step shows the user form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}


async def test_config_flow_same_switch_error(hass: HomeAssistant) -> None:
    """Selecting the same entity for both switches shows an error."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            "name": "Volet",
            CONF_SWITCH_UP: SWITCH_UP,
            CONF_SWITCH_DOWN: SWITCH_UP,  # same!
            **_DEFAULT_TIMES,
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "same_switch"}


async def test_config_flow_creates_entry(hass: HomeAssistant) -> None:
    """Valid input creates a config entry with correct data and options."""
    with patch(
        "custom_components.dual_switch_cover.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={
                "name": "Volet Salon",
                CONF_SWITCH_UP: SWITCH_UP,
                CONF_SWITCH_DOWN: SWITCH_DOWN,
                OPT_UP_TIME: 25.0,
                OPT_DOWN_TIME: 20.0,
                OPT_STARTUP_DELAY: 1.0,
            },
        )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == "Volet Salon"
    assert result["data"][CONF_SWITCH_UP] == SWITCH_UP
    assert result["data"][CONF_SWITCH_DOWN] == SWITCH_DOWN
    # Time values must be stored in options, not data
    assert OPT_UP_TIME not in result["data"]
    assert result["options"][OPT_UP_TIME] == 25.0
    assert result["options"][OPT_DOWN_TIME] == 20.0
    assert result["options"][OPT_STARTUP_DELAY] == 1.0


async def test_config_flow_default_times(hass: HomeAssistant) -> None:
    """Config flow stores default time values in options when not specified."""
    with patch(
        "custom_components.dual_switch_cover.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={
                "name": "Volet",
                CONF_SWITCH_UP: SWITCH_UP,
                CONF_SWITCH_DOWN: SWITCH_DOWN,
                **_DEFAULT_TIMES,
            },
        )

    assert result["options"][OPT_UP_TIME] == DEFAULT_UP_TIME
    assert result["options"][OPT_DOWN_TIME] == DEFAULT_DOWN_TIME
    assert result["options"][OPT_STARTUP_DELAY] == DEFAULT_STARTUP_DELAY


# ── Options flow ──────────────────────────────────────────────────────────────


async def _create_entry(hass: HomeAssistant) -> config_entries.ConfigEntry:
    """Helper: create and load a config entry."""
    with patch(
        "custom_components.dual_switch_cover.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={
                "name": "Volet",
                CONF_SWITCH_UP: SWITCH_UP,
                CONF_SWITCH_DOWN: SWITCH_DOWN,
                **_DEFAULT_TIMES,
            },
        )
    await hass.async_block_till_done()
    return hass.config_entries.async_entries(DOMAIN)[0]


async def test_options_flow_shows_form(hass: HomeAssistant) -> None:
    """Options flow shows a form pre-filled with current values."""
    entry = await _create_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"


async def test_options_flow_same_switch_error(hass: HomeAssistant) -> None:
    """Options flow rejects identical switch entities."""
    entry = await _create_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_SWITCH_UP: SWITCH_UP,
            CONF_SWITCH_DOWN: SWITCH_UP,
            **_DEFAULT_TIMES,
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "same_switch"}


async def test_options_flow_updates_hub(hass: HomeAssistant) -> None:
    """Options flow updates relay IDs and timing values on the live hub."""
    from custom_components.dual_switch_cover import DualSwitchCoverHub

    entry = await _create_entry(hass)

    NEW_UP = "switch.new_up"
    NEW_DOWN = "switch.new_down"

    hub = DualSwitchCoverHub(
        hass=hass,
        entry_id=entry.entry_id,
        name="Volet",
        switch_up_id=SWITCH_UP,
        switch_down_id=SWITCH_DOWN,
        up_time=30.0,
        down_time=30.0,
        startup_delay=0.0,
    )
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = hub

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_SWITCH_UP: NEW_UP,
            CONF_SWITCH_DOWN: NEW_DOWN,
            OPT_UP_TIME: 45.0,
            OPT_DOWN_TIME: 35.0,
            OPT_STARTUP_DELAY: 1.5,
        },
    )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    # Switches
    assert hub.switch_up_id == NEW_UP
    assert hub.switch_down_id == NEW_DOWN
    assert entry.data[CONF_SWITCH_UP] == NEW_UP
    assert entry.data[CONF_SWITCH_DOWN] == NEW_DOWN
    # Timing values
    assert hub.up_time == 45.0
    assert hub.down_time == 35.0
    assert hub.startup_delay == 1.5
    assert entry.options[OPT_UP_TIME] == 45.0
    assert entry.options[OPT_DOWN_TIME] == 35.0
    assert entry.options[OPT_STARTUP_DELAY] == 1.5
