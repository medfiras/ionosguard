"""tests/test_init.py"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ionosguard.const import (
    CONF_API_PREFIX,
    CONF_API_SECRET,
    DOMAIN,
    OPT_UPDATE_INTERVAL_MINUTES,
)
from custom_components.ionosguard.coordinator import IonosGuardData
from custom_components.ionosguard.models import DnsZone, DomainInfo


def _entry() -> MockConfigEntry:
    return MockConfigEntry(domain=DOMAIN, data={CONF_API_PREFIX: "prefix", CONF_API_SECRET: "secret"})


def _data() -> IonosGuardData:
    domain = DomainInfo(
        domain_id="d1", name="example.com", tld="com",
        expiration_date=datetime(2026, 11, 8, tzinfo=timezone.utc),
        auto_renew=True, transfer_lock=True, cancel_on_expire=False,
        dnssec_enabled=False, domain_type="DOMAIN", statuses={},
        domain_guard_enabled=False, nameservers=[],
    )
    zone = DnsZone(zone_id="z1", name="example.com", zone_type="NATIVE", records=[])
    return IonosGuardData(domains={"d1": domain}, zones={"z1": zone})


async def test_setup_entry_creates_coordinator_and_registers_services(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ionosguard.coordinator.IonosGuardCoordinator._async_update_data",
        return_value=_data(),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state.value == "loaded"
    assert DOMAIN in hass.data
    assert entry.entry_id in hass.data[DOMAIN]
    assert hass.services.has_service(DOMAIN, "dns_add_record")


async def test_unload_entry_removes_coordinator(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ionosguard.coordinator.IonosGuardCoordinator._async_update_data",
        return_value=_data(),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.entry_id not in hass.data.get(DOMAIN, {})
    assert not hass.services.has_service(DOMAIN, "dns_add_record")


async def test_options_update_reloads_entry_with_new_interval(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ionosguard.coordinator.IonosGuardCoordinator._async_update_data",
        return_value=_data(),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        hass.config_entries.async_update_entry(entry, options={OPT_UPDATE_INTERVAL_MINUTES: 5})
        await hass.async_block_till_done()

    assert entry.state.value == "loaded"
    reloaded_coordinator = hass.data[DOMAIN][entry.entry_id]
    assert reloaded_coordinator.update_interval == timedelta(minutes=5)
