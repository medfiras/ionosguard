"""Shared data models for IONOSGuard."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DomainInfo:
    """A single domain registered on the IONOS account."""

    domain_id: str
    name: str
    tld: str
    expiration_date: datetime
    auto_renew: bool
    transfer_lock: bool
    cancel_on_expire: bool
    dnssec_enabled: bool
    domain_type: str
    statuses: dict
    domain_guard_enabled: bool
    nameservers: list[str]


@dataclass(frozen=True)
class DnsRecord:
    """A single DNS record within a zone."""

    record_id: str
    name: str
    type: str
    content: str
    ttl: int
    disabled: bool
    prio: int | None = None


@dataclass(frozen=True)
class DnsZone:
    """A DNS zone and its records."""

    zone_id: str
    name: str
    zone_type: str
    records: list[DnsRecord]
