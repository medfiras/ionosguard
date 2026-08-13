"""Services for IONOSGuard."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .client import IonosApiError
from .const import (
    DOMAIN,
    SERVICE_DNS_ADD_RECORD,
    SERVICE_DNS_DELETE_RECORD,
    SERVICE_DNS_UPDATE_RECORD,
    SERVICE_FORCE_REFRESH,
)

ATTR_ENTRY_ID = "entry_id"
ATTR_ZONE_ID = "zone_id"
ATTR_RECORD_ID = "record_id"
ATTR_NAME = "name"
ATTR_TYPE = "type"
ATTR_CONTENT = "content"
ATTR_TTL = "ttl"
ATTR_PRIO = "prio"

_ADD_RECORD_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ENTRY_ID): cv.string,
        vol.Required(ATTR_ZONE_ID): cv.string,
        vol.Required(ATTR_NAME): cv.string,
        vol.Required(ATTR_TYPE): cv.string,
        vol.Required(ATTR_CONTENT): cv.string,
        vol.Optional(ATTR_TTL, default=3600): cv.positive_int,
        vol.Optional(ATTR_PRIO): cv.positive_int,
    }
)
_UPDATE_RECORD_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ENTRY_ID): cv.string,
        vol.Required(ATTR_ZONE_ID): cv.string,
        vol.Required(ATTR_RECORD_ID): cv.string,
        vol.Required(ATTR_CONTENT): cv.string,
        vol.Optional(ATTR_TTL, default=3600): cv.positive_int,
        vol.Optional(ATTR_PRIO): cv.positive_int,
    }
)
_DELETE_RECORD_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ENTRY_ID): cv.string,
        vol.Required(ATTR_ZONE_ID): cv.string,
        vol.Required(ATTR_RECORD_ID): cv.string,
    }
)
_FORCE_REFRESH_SCHEMA = vol.Schema({vol.Required(ATTR_ENTRY_ID): cv.string})

_services_registered = False


def async_setup_services(hass: HomeAssistant) -> None:
    """Register IONOSGuard services once, regardless of how many entries exist."""
    global _services_registered
    if _services_registered:
        return
    _services_registered = True

    def _get_coordinator(call: ServiceCall):
        entry_id = call.data[ATTR_ENTRY_ID]
        coordinator = hass.data.get(DOMAIN, {}).get(entry_id)
        if coordinator is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_entry_id",
                translation_placeholders={"entry_id": entry_id},
            )
        return coordinator

    async def _handle_add_record(call: ServiceCall) -> None:
        coordinator = _get_coordinator(call)
        try:
            await coordinator.client.async_add_dns_record(
                call.data[ATTR_ZONE_ID],
                call.data[ATTR_NAME],
                call.data[ATTR_TYPE],
                call.data[ATTR_CONTENT],
                call.data[ATTR_TTL],
                call.data.get(ATTR_PRIO),
            )
        except IonosApiError as err:
            raise ServiceValidationError(str(err)) from err
        await coordinator.async_request_refresh()

    async def _handle_update_record(call: ServiceCall) -> None:
        coordinator = _get_coordinator(call)
        try:
            await coordinator.client.async_update_dns_record(
                call.data[ATTR_ZONE_ID],
                call.data[ATTR_RECORD_ID],
                call.data[ATTR_CONTENT],
                call.data[ATTR_TTL],
                call.data.get(ATTR_PRIO),
            )
        except IonosApiError as err:
            raise ServiceValidationError(str(err)) from err
        await coordinator.async_request_refresh()

    async def _handle_delete_record(call: ServiceCall) -> None:
        coordinator = _get_coordinator(call)
        try:
            await coordinator.client.async_delete_dns_record(
                call.data[ATTR_ZONE_ID], call.data[ATTR_RECORD_ID]
            )
        except IonosApiError as err:
            raise ServiceValidationError(str(err)) from err
        await coordinator.async_request_refresh()

    async def _handle_force_refresh(call: ServiceCall) -> None:
        coordinator = _get_coordinator(call)
        await coordinator.async_request_refresh()

    hass.services.async_register(DOMAIN, SERVICE_DNS_ADD_RECORD, _handle_add_record, schema=_ADD_RECORD_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_DNS_UPDATE_RECORD, _handle_update_record, schema=_UPDATE_RECORD_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_DNS_DELETE_RECORD, _handle_delete_record, schema=_DELETE_RECORD_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_FORCE_REFRESH, _handle_force_refresh, schema=_FORCE_REFRESH_SCHEMA)


def async_unload_services(hass: HomeAssistant) -> None:
    """Remove IONOSGuard services once no config entries remain."""
    global _services_registered
    if not _services_registered:
        return
    _services_registered = False
    hass.services.async_remove(DOMAIN, SERVICE_DNS_ADD_RECORD)
    hass.services.async_remove(DOMAIN, SERVICE_DNS_UPDATE_RECORD)
    hass.services.async_remove(DOMAIN, SERVICE_DNS_DELETE_RECORD)
    hass.services.async_remove(DOMAIN, SERVICE_FORCE_REFRESH)
