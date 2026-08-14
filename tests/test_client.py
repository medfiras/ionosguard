"""tests/test_client.py"""

from datetime import datetime, timezone

import aiohttp
import pytest
from aioresponses import aioresponses
from yarl import URL

from custom_components.ionosguard.client import (
    DeveloperPortalClient,
    IonosApiError,
    IonosAuthError,
)

_DOMAIN_LIST_RESPONSE = {
    "count": 1,
    "domains": [{"id": "d1", "name": "example.com", "tld": "com", "cancelOnExpire": False}],
}

_DOMAIN_DETAIL_RESPONSE = {
    "id": "d1",
    "name": "example.com",
    "tld": "com",
    "authInfo": "secret",
    "transferLock": True,
    "autoRenew": True,
    "expirationDate": "2026-11-08T13:55:49.000Z",
    "dnsSecEnabled": False,
    "domainType": "DOMAIN",
    "transferLockAvailability": True,
    "cancelOnExpire": False,
    "domainGuardEnabled": False,
}

_DOMAIN_NAMESERVERS_RESPONSE = {
    "type": "DEFAULT",
    "nameservers": [{"name": "ns1044.ui-dns.de"}, {"name": "ns1031.ui-dns.org"}],
}

_DOMAIN_STATUSES_RESPONSE = {
    "domainStatuses": {
        "clientTransferProhibited": {
            "value": True,
            "reasons": [{"timestamp": "2023-11-08T13:55:50.125Z", "createdBy": "client", "intent": "client_request"}],
        }
    }
}

_ZONE_LIST_RESPONSE = [{"id": "z1", "name": "example.com", "type": "NATIVE"}]

_ZONE_DETAIL_RESPONSE = {
    "name": "example.com",
    "id": "z1",
    "type": "NATIVE",
    "records": [
        {
            "id": "r1",
            "name": "www.example.com",
            "rootName": "example.com",
            "type": "CNAME",
            "content": "example.com",
            "ttl": 60,
            "disabled": False,
            "changeDate": "2023-12-15T08:26:48.195Z",
        },
        {
            "id": "r2",
            "name": "example.com",
            "rootName": "example.com",
            "type": "MX",
            "content": "mx.example.com",
            "ttl": 3600,
            "prio": 10,
            "disabled": False,
            "changeDate": "2023-11-08T13:55:39.938Z",
        },
    ],
}


async def _client() -> DeveloperPortalClient:
    session = aiohttp.ClientSession()
    return DeveloperPortalClient(session, "prefix", "secret")


async def test_list_domains_returns_ids() -> None:
    client = await _client()
    with aioresponses() as m:
        m.get("https://api.hosting.ionos.com/domains/v1/domainitems", payload=_DOMAIN_LIST_RESPONSE)
        result = await client.async_list_domains()
    assert result == ["d1"]
    await client._session.close()


async def test_get_domain_parses_detail_and_statuses() -> None:
    client = await _client()
    with aioresponses() as m:
        m.get("https://api.hosting.ionos.com/domains/v1/domainitems/d1", payload=_DOMAIN_DETAIL_RESPONSE)
        m.get(
            "https://api.hosting.ionos.com/domains/v1/domainitems/d1/statuses",
            payload=_DOMAIN_STATUSES_RESPONSE,
        )
        m.get(
            "https://api.hosting.ionos.com/domains/v1/domainitems/d1/nameservers",
            payload=_DOMAIN_NAMESERVERS_RESPONSE,
        )
        domain = await client.async_get_domain("d1")
    assert domain.domain_id == "d1"
    assert domain.name == "example.com"
    assert domain.expiration_date == datetime(2026, 11, 8, 13, 55, 49, tzinfo=timezone.utc)
    assert domain.auto_renew is True
    assert domain.transfer_lock is True
    assert domain.cancel_on_expire is False
    assert domain.statuses == _DOMAIN_STATUSES_RESPONSE["domainStatuses"]
    assert domain.domain_guard_enabled is False
    assert domain.nameservers == ["ns1044.ui-dns.de", "ns1031.ui-dns.org"]
    await client._session.close()


async def test_list_dns_zones_returns_ids() -> None:
    client = await _client()
    with aioresponses() as m:
        m.get("https://api.hosting.ionos.com/dns/v1/zones", payload=_ZONE_LIST_RESPONSE)
        result = await client.async_list_dns_zones()
    assert result == ["z1"]
    await client._session.close()


async def test_get_dns_zone_parses_records_including_prio() -> None:
    client = await _client()
    with aioresponses() as m:
        m.get("https://api.hosting.ionos.com/dns/v1/zones/z1", payload=_ZONE_DETAIL_RESPONSE)
        zone = await client.async_get_dns_zone("z1")
    assert zone.zone_id == "z1"
    assert zone.zone_type == "NATIVE"
    assert len(zone.records) == 2
    assert zone.records[0].record_id == "r1"
    assert zone.records[0].prio is None
    assert zone.records[1].prio == 10
    await client._session.close()


async def test_auth_error_on_401() -> None:
    client = await _client()
    with aioresponses() as m:
        m.get("https://api.hosting.ionos.com/domains/v1/domainitems", status=401)
        with pytest.raises(IonosAuthError):
            await client.async_list_domains()
    await client._session.close()


async def test_api_error_uses_message_from_error_body() -> None:
    client = await _client()
    with aioresponses() as m:
        m.get(
            "https://api.hosting.ionos.com/domains/v1/domainitems/missing",
            status=404,
            payload=[{"code": "NOT_FOUND", "message": "Resource not found"}],
        )
        with pytest.raises(IonosApiError, match="Resource not found"):
            await client.async_get_domain("missing")
    await client._session.close()


async def test_add_dns_record_posts_record_array() -> None:
    client = await _client()
    with aioresponses() as m:
        m.post("https://api.hosting.ionos.com/dns/v1/zones/z1/records", status=201, payload=[])
        await client.async_add_dns_record("z1", "www.example.com", "CNAME", "example.com", 3600)
        request = m.requests[("POST", URL("https://api.hosting.ionos.com/dns/v1/zones/z1/records"))][0]
        assert request.kwargs["json"] == [
            {"name": "www.example.com", "type": "CNAME", "content": "example.com", "ttl": 3600}
        ]
    await client._session.close()


async def test_add_dns_record_includes_prio_when_given() -> None:
    client = await _client()
    with aioresponses() as m:
        m.post("https://api.hosting.ionos.com/dns/v1/zones/z1/records", status=201, payload=[])
        await client.async_add_dns_record("z1", "example.com", "MX", "mx.example.com", 3600, prio=10)
        request = m.requests[("POST", URL("https://api.hosting.ionos.com/dns/v1/zones/z1/records"))][0]
        assert request.kwargs["json"] == [
            {"name": "example.com", "type": "MX", "content": "mx.example.com", "ttl": 3600, "prio": 10}
        ]
    await client._session.close()


async def test_update_dns_record_puts_content() -> None:
    client = await _client()
    with aioresponses() as m:
        m.put("https://api.hosting.ionos.com/dns/v1/zones/z1/records/r1", status=200, payload={})
        await client.async_update_dns_record("z1", "r1", "new-content", 60)
        request = m.requests[("PUT", URL("https://api.hosting.ionos.com/dns/v1/zones/z1/records/r1"))][0]
        assert request.kwargs["json"] == {"content": "new-content", "ttl": 60}
    await client._session.close()


async def test_delete_dns_record_calls_delete() -> None:
    client = await _client()
    with aioresponses() as m:
        m.delete("https://api.hosting.ionos.com/dns/v1/zones/z1/records/r1", status=204)
        await client.async_delete_dns_record("z1", "r1")
    await client._session.close()
