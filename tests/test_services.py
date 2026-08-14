"""tests/test_services.py"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import ServiceCall
from homeassistant.exceptions import ServiceValidationError

from custom_components.ionosguard.client import IonosApiError
from custom_components.ionosguard.const import DOMAIN
from custom_components.ionosguard.coordinator import IonosGuardData
from custom_components.ionosguard.models import DnsRecord, DnsZone
from custom_components.ionosguard.services import async_setup_services, async_unload_services


def _zone_with_record() -> DnsZone:
    record = DnsRecord(
        record_id="r1", name="www.example.com", type="CNAME", content="example.com", ttl=120, prio=10, disabled=False
    )
    return DnsZone(zone_id="z1", name="example.com", zone_type="NATIVE", records=[record])


def _fake_coordinator() -> MagicMock:
    coordinator = MagicMock()
    coordinator.client = AsyncMock()
    coordinator.async_request_refresh = AsyncMock()
    coordinator.data = IonosGuardData(domains={}, zones={"z1": _zone_with_record()})
    return coordinator


async def test_unknown_entry_id_raises_service_validation_error(hass) -> None:
    async_setup_services(hass)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "dns_add_record",
            {
                "entry_id": "missing",
                "zone_id": "z1",
                "name": "www.example.com",
                "type": "CNAME",
                "content": "example.com",
            },
            blocking=True,
        )
    async_unload_services(hass)


async def test_dns_add_record_calls_client_and_refreshes(hass) -> None:
    async_setup_services(hass)
    coordinator = _fake_coordinator()
    hass.data.setdefault(DOMAIN, {})["entry1"] = coordinator

    await hass.services.async_call(
        DOMAIN, "dns_add_record",
        {
            "entry_id": "entry1",
            "zone_id": "z1",
            "name": "www.example.com",
            "type": "CNAME",
            "content": "example.com",
            "ttl": 3600,
        },
        blocking=True,
    )

    coordinator.client.async_add_dns_record.assert_awaited_once_with(
        "z1", "www.example.com", "CNAME", "example.com", 3600, None
    )
    coordinator.async_request_refresh.assert_awaited_once()
    async_unload_services(hass)


async def test_dns_add_record_rejects_unknown_zone_id(hass) -> None:
    async_setup_services(hass)
    coordinator = _fake_coordinator()
    hass.data.setdefault(DOMAIN, {})["entry1"] = coordinator

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "dns_add_record",
            {
                "entry_id": "entry1",
                "zone_id": "unknown-zone",
                "name": "www.example.com",
                "type": "CNAME",
                "content": "example.com",
            },
            blocking=True,
        )
    coordinator.client.async_add_dns_record.assert_not_awaited()
    async_unload_services(hass)


async def test_dns_update_record_fills_in_missing_fields_from_current_record(hass) -> None:
    async_setup_services(hass)
    coordinator = _fake_coordinator()
    hass.data.setdefault(DOMAIN, {})["entry1"] = coordinator

    await hass.services.async_call(
        DOMAIN, "dns_update_record",
        {"entry_id": "entry1", "zone_id": "z1", "record_id": "r1", "content": "new.example.com"},
        blocking=True,
    )

    coordinator.client.async_update_dns_record.assert_awaited_once_with(
        "z1", "r1", "new.example.com", 120, 10
    )
    coordinator.async_request_refresh.assert_awaited_once()
    async_unload_services(hass)


async def test_dns_update_record_rejects_unknown_record_id(hass) -> None:
    async_setup_services(hass)
    coordinator = _fake_coordinator()
    hass.data.setdefault(DOMAIN, {})["entry1"] = coordinator

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "dns_update_record",
            {"entry_id": "entry1", "zone_id": "z1", "record_id": "missing", "content": "x"},
            blocking=True,
        )
    coordinator.client.async_update_dns_record.assert_not_awaited()
    async_unload_services(hass)


async def test_dns_delete_record_calls_client_and_refreshes(hass) -> None:
    async_setup_services(hass)
    coordinator = _fake_coordinator()
    hass.data.setdefault(DOMAIN, {})["entry1"] = coordinator

    await hass.services.async_call(
        DOMAIN, "dns_delete_record",
        {"entry_id": "entry1", "zone_id": "z1", "record_id": "r1"},
        blocking=True,
    )

    coordinator.client.async_delete_dns_record.assert_awaited_once_with("z1", "r1")
    coordinator.async_request_refresh.assert_awaited_once()
    async_unload_services(hass)


async def test_dns_add_record_wraps_api_error_as_service_validation_error(hass) -> None:
    async_setup_services(hass)
    coordinator = _fake_coordinator()
    coordinator.client.async_add_dns_record = AsyncMock(side_effect=IonosApiError("boom"))
    hass.data.setdefault(DOMAIN, {})["entry1"] = coordinator

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "dns_add_record",
            {
                "entry_id": "entry1",
                "zone_id": "z1",
                "name": "www.example.com",
                "type": "CNAME",
                "content": "example.com",
            },
            blocking=True,
        )
    async_unload_services(hass)


async def test_force_refresh_calls_coordinator(hass) -> None:
    async_setup_services(hass)
    coordinator = _fake_coordinator()
    hass.data.setdefault(DOMAIN, {})["entry1"] = coordinator

    await hass.services.async_call(DOMAIN, "force_refresh", {"entry_id": "entry1"}, blocking=True)

    coordinator.async_request_refresh.assert_awaited_once()
    async_unload_services(hass)
