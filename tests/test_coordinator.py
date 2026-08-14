"""tests/test_coordinator.py"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ionosguard.client import IonosApiError, IonosAuthError
from custom_components.ionosguard.const import CONF_API_PREFIX, CONF_API_SECRET, DOMAIN
from custom_components.ionosguard.coordinator import IonosGuardCoordinator
from custom_components.ionosguard.models import DnsZone, DomainInfo


def _entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, data={CONF_API_PREFIX: "prefix", CONF_API_SECRET: "secret"}
    )


def _domain(domain_id: str) -> DomainInfo:
    return DomainInfo(
        domain_id=domain_id,
        name="example.com",
        tld="com",
        expiration_date=datetime(2026, 11, 8, tzinfo=timezone.utc),
        auto_renew=True,
        transfer_lock=True,
        cancel_on_expire=False,
        dnssec_enabled=False,
        domain_type="DOMAIN",
        statuses={},
        domain_guard_enabled=False,
        nameservers=[],
    )


def _zone(zone_id: str) -> DnsZone:
    return DnsZone(zone_id=zone_id, name="example.com", zone_type="NATIVE", records=[])


async def test_update_data_fetches_all_domains_and_zones(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    client = AsyncMock()
    client.async_list_domains = AsyncMock(return_value=["d1"])
    client.async_get_domain = AsyncMock(return_value=_domain("d1"))
    client.async_list_dns_zones = AsyncMock(return_value=["z1"])
    client.async_get_dns_zone = AsyncMock(return_value=_zone("z1"))

    coordinator = IonosGuardCoordinator(hass, entry, client)
    data = await coordinator._async_update_data()

    assert data.domains == {"d1": _domain("d1")}
    assert data.zones == {"z1": _zone("z1")}


async def test_update_data_survives_one_domain_failing(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    client = AsyncMock()
    client.async_list_domains = AsyncMock(return_value=["d1", "d2"])
    client.async_get_domain = AsyncMock(side_effect=[IonosApiError("boom"), _domain("d2")])
    client.async_list_dns_zones = AsyncMock(return_value=[])

    coordinator = IonosGuardCoordinator(hass, entry, client)
    data = await coordinator._async_update_data()

    assert data.domains == {"d2": _domain("d2")}


async def test_update_data_raises_config_entry_auth_failed_on_bad_key(hass) -> None:
    from homeassistant.exceptions import ConfigEntryAuthFailed

    entry = _entry()
    entry.add_to_hass(hass)
    client = AsyncMock()
    client.async_list_domains = AsyncMock(side_effect=IonosAuthError("bad key"))

    coordinator = IonosGuardCoordinator(hass, entry, client)
    try:
        await coordinator._async_update_data()
        assert False, "expected ConfigEntryAuthFailed"
    except ConfigEntryAuthFailed:
        pass


async def test_update_data_raises_update_failed_when_both_lists_fail(hass) -> None:
    from homeassistant.helpers.update_coordinator import UpdateFailed

    entry = _entry()
    entry.add_to_hass(hass)
    client = AsyncMock()
    client.async_list_domains = AsyncMock(side_effect=IonosApiError("boom"))
    client.async_list_dns_zones = AsyncMock(side_effect=IonosApiError("boom"))

    coordinator = IonosGuardCoordinator(hass, entry, client)
    try:
        await coordinator._async_update_data()
        assert False, "expected UpdateFailed"
    except UpdateFailed:
        pass
