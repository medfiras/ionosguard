"""tests/test_binary_sensor.py"""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ionosguard.binary_sensor import DomainExpiringSoonBinarySensor
from custom_components.ionosguard.const import CONF_API_PREFIX, CONF_API_SECRET, DOMAIN, OPT_EXPIRY_WARNING_DAYS
from custom_components.ionosguard.coordinator import IonosGuardData
from custom_components.ionosguard.models import DomainInfo


def _domain(expiration_date: datetime) -> DomainInfo:
    return DomainInfo(
        domain_id="d1",
        name="example.com",
        tld="com",
        expiration_date=expiration_date,
        auto_renew=True,
        transfer_lock=True,
        cancel_on_expire=False,
        dnssec_enabled=False,
        domain_type="DOMAIN",
        statuses={},
        domain_guard_enabled=False,
        nameservers=[],
    )


def _entry(**options) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, data={CONF_API_PREFIX: "p", CONF_API_SECRET: "s"}, options=options
    )


def test_is_on_when_expiring_within_default_window(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.data = IonosGuardData(
        domains={"d1": _domain(datetime.now(timezone.utc) + timedelta(days=5))}, zones={}
    )
    entity = DomainExpiringSoonBinarySensor.__new__(DomainExpiringSoonBinarySensor)
    entity.coordinator = coordinator
    entity._domain_id = "d1"
    entity._entry = entry
    assert entity.is_on is True


def test_is_off_when_expiring_far_in_the_future(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.data = IonosGuardData(
        domains={"d1": _domain(datetime.now(timezone.utc) + timedelta(days=200))}, zones={}
    )
    entity = DomainExpiringSoonBinarySensor.__new__(DomainExpiringSoonBinarySensor)
    entity.coordinator = coordinator
    entity._domain_id = "d1"
    entity._entry = entry
    assert entity.is_on is False


def test_respects_configured_warning_window(hass) -> None:
    entry = _entry(**{OPT_EXPIRY_WARNING_DAYS: 60})
    entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.data = IonosGuardData(
        domains={"d1": _domain(datetime.now(timezone.utc) + timedelta(days=45))}, zones={}
    )
    entity = DomainExpiringSoonBinarySensor.__new__(DomainExpiringSoonBinarySensor)
    entity.coordinator = coordinator
    entity._domain_id = "d1"
    entity._entry = entry
    assert entity.is_on is True


def test_unavailable_when_domain_missing(hass) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.data = IonosGuardData(domains={}, zones={})
    entity = DomainExpiringSoonBinarySensor.__new__(DomainExpiringSoonBinarySensor)
    entity.coordinator = coordinator
    entity._domain_id = "missing-domain"
    entity._entry = entry
    assert entity.available is False
