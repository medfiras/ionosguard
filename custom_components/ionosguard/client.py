"""HTTP client for the IONOS Developer Portal API (Domains + DNS)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import aiohttp

from .models import DnsRecord, DnsZone, DomainInfo

_BASE_URL = "https://api.hosting.ionos.com"


class IonosApiError(Exception):
    """Raised when the IONOS API returns an error response."""


class IonosAuthError(IonosApiError):
    """Raised when the API key is rejected (401/403)."""


class DeveloperPortalClient:
    """Client for the IONOS Developer Portal API (Domains + DNS)."""

    def __init__(self, session: aiohttp.ClientSession, api_prefix: str, api_secret: str) -> None:
        self._session = session
        self._headers = {
            "X-API-Key": f"{api_prefix}.{api_secret}",
            "Accept": "application/json",
        }

    async def _request(self, method: str, path: str, json: Any = None) -> Any:
        headers = dict(self._headers)
        if json is not None:
            headers["Content-Type"] = "application/json"
        async with self._session.request(
            method, f"{_BASE_URL}{path}", headers=headers, json=json
        ) as resp:
            if resp.status in (401, 403):
                raise IonosAuthError(f"Authentication failed ({resp.status})")
            if resp.status >= 400:
                body = await resp.json(content_type=None)
                message = body[0]["message"] if body else f"HTTP {resp.status}"
                raise IonosApiError(message)
            if resp.status == 204:
                return None
            return await resp.json(content_type=None)

    # -- Domains ----------------------------------------------------

    async def async_list_domains(self) -> list[str]:
        """Return the ids of every domain on the account."""
        result = await self._request("GET", "/domains/v1/domainitems")
        return [d["id"] for d in result.get("domains", [])]

    async def async_get_domain(self, domain_id: str) -> DomainInfo:
        """Return full detail for a single domain."""
        result = await self._request("GET", f"/domains/v1/domainitems/{domain_id}")
        statuses = await self._request("GET", f"/domains/v1/domainitems/{domain_id}/statuses")
        nameservers = await self._request("GET", f"/domains/v1/domainitems/{domain_id}/nameservers")
        return DomainInfo(
            domain_id=result["id"],
            name=result["name"],
            tld=result["tld"],
            expiration_date=datetime.fromisoformat(result["expirationDate"].replace("Z", "+00:00")),
            auto_renew=result["autoRenew"],
            transfer_lock=result["transferLock"],
            cancel_on_expire=result["cancelOnExpire"],
            dnssec_enabled=result["dnsSecEnabled"],
            domain_type=result["domainType"],
            statuses=statuses.get("domainStatuses", {}),
            domain_guard_enabled=result["domainGuardEnabled"],
            nameservers=[ns["name"] for ns in nameservers.get("nameservers", [])],
        )

    # -- DNS ----------------------------------------------------------

    async def async_list_dns_zones(self) -> list[str]:
        """Return the ids of every DNS zone on the account."""
        result = await self._request("GET", "/dns/v1/zones")
        return [z["id"] for z in result]

    async def async_get_dns_zone(self, zone_id: str) -> DnsZone:
        """Return a zone and all of its records."""
        result = await self._request("GET", f"/dns/v1/zones/{zone_id}")
        return DnsZone(
            zone_id=result["id"],
            name=result["name"],
            zone_type=result["type"],
            records=[
                DnsRecord(
                    record_id=r["id"],
                    name=r["name"],
                    type=r["type"],
                    content=r["content"],
                    ttl=r["ttl"],
                    disabled=r["disabled"],
                    prio=r.get("prio"),
                )
                for r in result.get("records", [])
            ],
        )

    async def async_add_dns_record(
        self,
        zone_id: str,
        name: str,
        record_type: str,
        content: str,
        ttl: int,
        prio: int | None = None,
    ) -> None:
        """Add a record to a zone."""
        record: dict[str, Any] = {"name": name, "type": record_type, "content": content, "ttl": ttl}
        if prio is not None:
            record["prio"] = prio
        await self._request("POST", f"/dns/v1/zones/{zone_id}/records", json=[record])

    async def async_update_dns_record(
        self, zone_id: str, record_id: str, content: str, ttl: int, prio: int | None = None
    ) -> None:
        """Replace a single record's content/ttl/prio."""
        record: dict[str, Any] = {"content": content, "ttl": ttl}
        if prio is not None:
            record["prio"] = prio
        await self._request("PUT", f"/dns/v1/zones/{zone_id}/records/{record_id}", json=record)

    async def async_delete_dns_record(self, zone_id: str, record_id: str) -> None:
        """Delete a single record."""
        await self._request("DELETE", f"/dns/v1/zones/{zone_id}/records/{record_id}")
