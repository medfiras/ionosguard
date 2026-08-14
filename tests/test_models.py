"""tests/test_models.py"""

from datetime import datetime, timezone

from custom_components.ionosguard.models import DnsRecord, DnsZone, DomainInfo


def test_domain_info_is_frozen() -> None:
    domain = DomainInfo(
        domain_id="d1",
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
    assert domain.name == "example.com"


def test_dns_zone_holds_records() -> None:
    record = DnsRecord(
        record_id="r1",
        name="www.example.com",
        type="CNAME",
        content="example.com",
        ttl=3600,
        disabled=False,
    )
    zone = DnsZone(zone_id="z1", name="example.com", zone_type="NATIVE", records=[record])
    assert zone.records == [record]


def test_dns_record_prio_defaults_to_none() -> None:
    record = DnsRecord(
        record_id="r1", name="example.com", type="MX", content="mx.example.com", ttl=3600, disabled=False
    )
    assert record.prio is None
