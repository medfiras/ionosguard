"""DataUpdateCoordinator for IONOSGuard."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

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

        domain_ids, domains_failed = await self._safe_list(self.client.async_list_domains)
        for domain_id in domain_ids:
            try:
                domains[domain_id] = await self.client.async_get_domain(domain_id)
            except IonosApiError as err:
                _LOGGER.debug("Could not refresh domain %s this cycle: %s", domain_id, err)

        zone_ids, zones_failed = await self._safe_list(self.client.async_list_dns_zones)
        for zone_id in zone_ids:
            try:
                zones[zone_id] = await self.client.async_get_dns_zone(zone_id)
            except IonosApiError as err:
                _LOGGER.debug("Could not refresh zone %s this cycle: %s", zone_id, err)

        if domains_failed and zones_failed:
            raise UpdateFailed("Could not reach the IONOS API for domains or DNS zones this cycle")

        return IonosGuardData(domains=domains, zones=zones)

    async def _safe_list(self, list_call) -> tuple[list[str], bool]:
        """Call a list_* client method; return (ids, failed) instead of raising on a transient error."""
        try:
            return await list_call(), False
        except IonosAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except (IonosApiError, aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.debug("Could not list resources this cycle: %s", err)
            return [], True
