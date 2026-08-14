"""tests/test_sensor.py"""

from datetime import datetime, timezone
from unittest.mock import MagicMock

from custom_components.ionosguard.coordinator import IonosGuardData
from custom_components.ionosguard.models import DnsRecord, DnsZone, DomainInfo
from custom_components.ionosguard.sensor import DnsZoneRecordCountSensor, DomainExpirationSensor


def _domain() -> DomainInfo:
    return DomainInfo(
        domain_id="d1",
        name="example.com",
        tld="com",
        expiration_date=datetime(2026, 11, 8, tzinfo=timezone.utc),
        auto_renew=True,
        transfer_lock=True,
        cancel_on_expire=False,
        dnssec_enabled=False,
        domain_type="DOMAIN",
        statuses={"clientTransferProhibited": {"value": True}},
        domain_guard_enabled=False,
        nameservers=["ns1044.ui-dns.de", "ns1031.ui-dns.org"],
    )


def _zone() -> DnsZone:
    record = DnsRecord(record_id="r1", name="www.example.com", type="CNAME", content="example.com", ttl=3600, disabled=False)
    return DnsZone(zone_id="z1", name="example.com", zone_type="NATIVE", records=[record, record])


def _coordinator() -> MagicMock:
    coordinator = MagicMock()
    coordinator.data = IonosGuardData(domains={"d1": _domain()}, zones={"z1": _zone()})
    return coordinator


def test_domain_expiration_sensor_reads_expiration_date() -> None:
    entity = DomainExpirationSensor.__new__(DomainExpirationSensor)
    entity.coordinator = _coordinator()
    entity._domain_id = "d1"
    assert entity.native_value == datetime(2026, 11, 8, tzinfo=timezone.utc)


def test_domain_expiration_sensor_exposes_attributes() -> None:
    entity = DomainExpirationSensor.__new__(DomainExpirationSensor)
    entity.coordinator = _coordinator()
    entity._domain_id = "d1"
    attrs = entity.extra_state_attributes
    assert attrs["auto_renew"] is True
    assert attrs["tld"] == "com"
    assert attrs["statuses"] == {"clientTransferProhibited": {"value": True}}
    assert attrs["domain_id"] == "d1"
    assert attrs["domain_guard_enabled"] is False
    assert attrs["nameservers"] == ["ns1044.ui-dns.de", "ns1031.ui-dns.org"]


def test_dns_zone_record_count_sensor_counts_records() -> None:
    entity = DnsZoneRecordCountSensor.__new__(DnsZoneRecordCountSensor)
    entity.coordinator = _coordinator()
    entity._zone_id = "z1"
    assert entity.native_value == 2


def test_dns_zone_record_count_sensor_exposes_zone_id_and_records() -> None:
    entity = DnsZoneRecordCountSensor.__new__(DnsZoneRecordCountSensor)
    entity.coordinator = _coordinator()
    entity._zone_id = "z1"
    attrs = entity.extra_state_attributes
    assert attrs["zone_id"] == "z1"
    assert isinstance(attrs["records"], list)
    assert any(record["id"] == "r1" for record in attrs["records"])


def test_domain_sensor_has_entity_name() -> None:
    entity = DomainExpirationSensor.__new__(DomainExpirationSensor)
    assert entity.has_entity_name is True


def test_domain_expiration_sensor_unavailable_when_domain_missing() -> None:
    entity = DomainExpirationSensor.__new__(DomainExpirationSensor)
    entity.coordinator = _coordinator()
    entity._domain_id = "missing-domain"
    assert entity.available is False


def test_dns_zone_record_count_sensor_unavailable_when_zone_missing() -> None:
    entity = DnsZoneRecordCountSensor.__new__(DnsZoneRecordCountSensor)
    entity.coordinator = _coordinator()
    entity._zone_id = "missing-zone"
    assert entity.available is False
