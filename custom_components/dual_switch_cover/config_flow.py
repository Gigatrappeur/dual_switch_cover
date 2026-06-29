"""Config flow for Dual Switch Cover."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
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

_TIME_NUMBER = selector.NumberSelectorConfig(
    min=1,
    max=300,
    step=0.5,
    unit_of_measurement="s",
    mode=selector.NumberSelectorMode.BOX,
)

_DELAY_NUMBER = selector.NumberSelectorConfig(
    min=0,
    max=10,
    step=0.1,
    unit_of_measurement="s",
    mode=selector.NumberSelectorMode.BOX,
)


class DualSwitchCoverConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Dual Switch Cover."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            if user_input[CONF_SWITCH_UP] == user_input[CONF_SWITCH_DOWN]:
                errors["base"] = "same_switch"
            else:
                title = user_input.pop("name")
                options = {
                    OPT_UP_TIME: user_input.pop(OPT_UP_TIME),
                    OPT_DOWN_TIME: user_input.pop(OPT_DOWN_TIME),
                    OPT_STARTUP_DELAY: user_input.pop(OPT_STARTUP_DELAY),
                }
                return self.async_create_entry(
                    title=title, data=user_input, options=options
                )

        schema = vol.Schema(
            {
                vol.Required("name", default="Volet"): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
                ),
                vol.Required(CONF_SWITCH_UP): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch")
                ),
                vol.Required(CONF_SWITCH_DOWN): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch")
                ),
                vol.Optional(OPT_UP_TIME, default=DEFAULT_UP_TIME): selector.NumberSelector(
                    _TIME_NUMBER
                ),
                vol.Optional(OPT_DOWN_TIME, default=DEFAULT_DOWN_TIME): selector.NumberSelector(
                    _TIME_NUMBER
                ),
                vol.Optional(OPT_STARTUP_DELAY, default=DEFAULT_STARTUP_DELAY): selector.NumberSelector(
                    _DELAY_NUMBER
                ),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Return the options flow handler for this config entry."""
        return DualSwitchCoverOptionsFlow(config_entry)


class DualSwitchCoverOptionsFlow(config_entries.OptionsFlow):
    """Allow reconfiguring switches and timing parameters after initial setup."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialise the options flow with the existing config entry."""
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        """Handle the options step — lets the user change relays and timing values."""
        errors: dict[str, str] = {}

        if user_input is not None:
            if user_input[CONF_SWITCH_UP] == user_input[CONF_SWITCH_DOWN]:
                errors["base"] = "same_switch"
            else:
                # Persist relay changes back into entry.data
                self.hass.config_entries.async_update_entry(
                    self._entry,
                    data={
                        **self._entry.data,
                        CONF_SWITCH_UP: user_input[CONF_SWITCH_UP],
                        CONF_SWITCH_DOWN: user_input[CONF_SWITCH_DOWN],
                    },
                )
                # Propagate all changes to the live hub immediately
                hub = self.hass.data[DOMAIN][self._entry.entry_id]
                hub.switch_up_id = user_input[CONF_SWITCH_UP]
                hub.switch_down_id = user_input[CONF_SWITCH_DOWN]
                hub.up_time = float(user_input[OPT_UP_TIME])
                hub.down_time = float(user_input[OPT_DOWN_TIME])
                hub.startup_delay = float(user_input[OPT_STARTUP_DELAY])

                return self.async_create_entry(
                    title="",
                    data={
                        OPT_UP_TIME: float(user_input[OPT_UP_TIME]),
                        OPT_DOWN_TIME: float(user_input[OPT_DOWN_TIME]),
                        OPT_STARTUP_DELAY: float(user_input[OPT_STARTUP_DELAY]),
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SWITCH_UP,
                    default=self._entry.data.get(CONF_SWITCH_UP),
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch")
                ),
                vol.Required(
                    CONF_SWITCH_DOWN,
                    default=self._entry.data.get(CONF_SWITCH_DOWN),
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch")
                ),
                vol.Optional(
                    OPT_UP_TIME,
                    default=self._entry.options.get(OPT_UP_TIME, DEFAULT_UP_TIME),
                ): selector.NumberSelector(_TIME_NUMBER),
                vol.Optional(
                    OPT_DOWN_TIME,
                    default=self._entry.options.get(OPT_DOWN_TIME, DEFAULT_DOWN_TIME),
                ): selector.NumberSelector(_TIME_NUMBER),
                vol.Optional(
                    OPT_STARTUP_DELAY,
                    default=self._entry.options.get(OPT_STARTUP_DELAY, DEFAULT_STARTUP_DELAY),
                ): selector.NumberSelector(_DELAY_NUMBER),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
        )
