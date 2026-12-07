"""Select the ZHA device for the standalone technical candidate."""

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import selector

from . import DOMAIN


class ScheduleConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create a single independently managed ZBL panel entry."""

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Bind an administrator-selected ZHA device to the panel."""
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=vol.Schema({
                    vol.Required("device_id"): selector.DeviceSelector(selector.DeviceSelectorConfig(integration="zha")),
                }),
            )
        await self.async_set_unique_id(DOMAIN)
        return self.async_create_entry(title="ZBL Weekly Schedule", data={"device_id": user_input["device_id"]})
