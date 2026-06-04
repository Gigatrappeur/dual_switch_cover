"""Config flow for Dual Switch Cover."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import CONF_SWITCH_DOWN, CONF_SWITCH_UP, DOMAIN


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
                return self.async_create_entry(title=title, data=user_input)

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
    """Allow reconfiguring the two relay switches after initial setup."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialise the options flow with the existing config entry."""
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        """Handle the options step — lets the user change the two relay entities."""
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
                # Propagate to the live hub so it takes effect immediately
                hub = self.hass.data[DOMAIN][self._entry.entry_id]
                hub.switch_up_id = user_input[CONF_SWITCH_UP]
                hub.switch_down_id = user_input[CONF_SWITCH_DOWN]

                return self.async_create_entry(title="", data=self._entry.options)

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
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
        )
