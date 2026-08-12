"""DataUpdateCoordinator for IONOSGuard."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .client import DeveloperPortalClient, IonosApiError, IonosAuthError
from .const import DEFAULT_UPDATE_INTERVAL_MINUTES, OPT_UPDATE_INTERVAL_MINUTES
from .models import DnsZone, DomainInfo

_LOGGER = logging.getLogger(__name__)


@dataclass
class IonosGuardData:
    """Data fetched from the IONOS Developer Portal on each update cycle."""

    domains: dict[str, DomainInfo]
    zones: dict[str, DnsZone]


class IonosGuardCoordinator(DataUpdateCoordinator[IonosGuardData]):
    """Fetch domains and DNS zones on a schedule."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: DeveloperPortalClient) -> None:
        interval_minutes = entry.options.get(OPT_UPDATE_INTERVAL_MINUTES, DEFAULT_UPDATE_INTERVAL_MINUTES)
        super().__init__(
            hass,
            _LOGGER,
            name=f"ionosguard_{entry.entry_id}",
            update_interval=timedelta(minutes=interval_minutes),
        )
        self.entry = entry
        self.client = client

    async def _async_update_data(self) -> IonosGuardData:
        domains: dict[str, DomainInfo] = {}
        zones: dict[str, DnsZone] = {}

        try:
            domain_ids = await self.client.async_list_domains()
        except IonosAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except IonosApiError as err:
            _LOGGER.debug("Could not list domains this cycle: %s", err)
            domain_ids = []

        for domain_id in domain_ids:
            try:
                domains[domain_id] = await self.client.async_get_domain(domain_id)
            except IonosApiError as err:
                _LOGGER.debug("Could not refresh domain %s this cycle: %s", domain_id, err)

        try:
            zone_ids = await self.client.async_list_dns_zones()
        except IonosAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except IonosApiError as err:
            _LOGGER.debug("Could not list DNS zones this cycle: %s", err)
            zone_ids = []

        for zone_id in zone_ids:
            try:
                zones[zone_id] = await self.client.async_get_dns_zone(zone_id)
            except IonosApiError as err:
                _LOGGER.debug("Could not refresh zone %s this cycle: %s", zone_id, err)

        return IonosGuardData(domains=domains, zones=zones)
