"""Config flow for IONOSGuard."""

from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import DeveloperPortalClient, IonosApiError, IonosAuthError
from .const import (
    CONF_API_PREFIX,
    CONF_API_SECRET,
    DEFAULT_EXPIRY_WARNING_DAYS,
    DEFAULT_UPDATE_INTERVAL_MINUTES,
    DOMAIN,
    OPT_EXPIRY_WARNING_DAYS,
    OPT_UPDATE_INTERVAL_MINUTES,
)

_STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_PREFIX): str,
        vol.Required(CONF_API_SECRET): str,
    }
)


class IonosGuardConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for IONOSGuard."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            client = DeveloperPortalClient(session, user_input[CONF_API_PREFIX], user_input[CONF_API_SECRET])
            try:
                domain_ids = await client.async_list_domains()
                zone_ids = await client.async_list_dns_zones()
            except IonosAuthError:
                errors["base"] = "invalid_auth"
            except IonosApiError:
                errors["base"] = "cannot_connect"
            except aiohttp.ClientError:
                errors["base"] = "cannot_connect"
            else:
                if not domain_ids and not zone_ids:
                    errors["base"] = "no_resources_found"
                else:
                    await self.async_set_unique_id(user_input[CONF_API_PREFIX])
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title="IONOSGuard", data=user_input)

        return self.async_show_form(step_id="user", data_schema=_STEP_USER_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Handle reauthentication triggered by ConfigEntryAuthFailed."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            client = DeveloperPortalClient(session, user_input[CONF_API_PREFIX], user_input[CONF_API_SECRET])
            try:
                await client.async_list_domains()
            except IonosAuthError:
                errors["base"] = "invalid_auth"
            except IonosApiError:
                errors["base"] = "cannot_connect"
            except aiohttp.ClientError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(self._get_reauth_entry(), data=user_input)

        return self.async_show_form(step_id="reauth_confirm", data_schema=_STEP_USER_SCHEMA, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> IonosGuardOptionsFlow:
        return IonosGuardOptionsFlow()


class IonosGuardOptionsFlow(OptionsFlow):
    """Handle IONOSGuard options (refresh frequency, expiry warning threshold)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        schema = vol.Schema(
            {
                vol.Required(
                    OPT_UPDATE_INTERVAL_MINUTES,
                    default=self.config_entry.options.get(
                        OPT_UPDATE_INTERVAL_MINUTES, DEFAULT_UPDATE_INTERVAL_MINUTES
                    ),
                ): int,
                vol.Required(
                    OPT_EXPIRY_WARNING_DAYS,
                    default=self.config_entry.options.get(
                        OPT_EXPIRY_WARNING_DAYS, DEFAULT_EXPIRY_WARNING_DAYS
                    ),
                ): int,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
