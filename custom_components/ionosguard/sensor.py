"""Sensor platform for IONOSGuard."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import IonosGuardCoordinator
from .models import DnsZone, DomainInfo


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up IONOSGuard sensors from a config entry."""
    coordinator: IonosGuardCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [
        DomainExpirationSensor(coordinator, domain_id) for domain_id in coordinator.data.domains
    ]
    entities.extend(
        DnsZoneRecordCountSensor(coordinator, zone_id) for zone_id in coordinator.data.zones
    )
    async_add_entities(entities)


class DomainExpirationSensor(CoordinatorEntity[IonosGuardCoordinator], SensorEntity):
    """Expiration date for a single domain."""

    _attr_has_entity_name = True
    _attr_translation_key = "expiration_date"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: IonosGuardCoordinator, domain_id: str) -> None:
        super().__init__(coordinator)
        self._domain_id = domain_id
        self._attr_unique_id = f"{domain_id}_expiration_date"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, domain_id)},
            name=self._domain.name,
            manufacturer="IONOS",
            model="Domain",
        )

    @property
    def _domain(self) -> DomainInfo:
        return self.coordinator.data.domains[self._domain_id]

    @property
    def available(self) -> bool:
        return super().available and self._domain_id in self.coordinator.data.domains

    @property
    def native_value(self):
        return self._domain.expiration_date

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        domain = self._domain
        return {
            "domain_id": self._domain_id,
            "tld": domain.tld,
            "auto_renew": domain.auto_renew,
            "transfer_lock": domain.transfer_lock,
            "cancel_on_expire": domain.cancel_on_expire,
            "dnssec_enabled": domain.dnssec_enabled,
            "domain_type": domain.domain_type,
            "statuses": domain.statuses,
            "domain_guard_enabled": domain.domain_guard_enabled,
            "nameservers": domain.nameservers,
        }


class DnsZoneRecordCountSensor(CoordinatorEntity[IonosGuardCoordinator], SensorEntity):
    """Number of DNS records in a zone."""

    _attr_has_entity_name = True
    _attr_translation_key = "record_count"

    def __init__(self, coordinator: IonosGuardCoordinator, zone_id: str) -> None:
        super().__init__(coordinator)
        self._zone_id = zone_id
        self._attr_unique_id = f"{zone_id}_record_count"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, zone_id)},
            name=self._zone.name,
            manufacturer="IONOS",
            model="DNS Zone",
        )

    @property
    def _zone(self) -> DnsZone:
        return self.coordinator.data.zones[self._zone_id]

    @property
    def available(self) -> bool:
        return super().available and self._zone_id in self.coordinator.data.zones

    @property
    def native_value(self) -> int:
        return len(self._zone.records)

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        zone = self._zone
        return {
            "zone_id": self._zone_id,
            "zone_type": zone.zone_type,
            "records": [
                {
                    "id": record.record_id,
                    "name": record.name,
                    "type": record.type,
                    "content": record.content,
                    "ttl": record.ttl,
                    "prio": record.prio,
                }
                for record in zone.records
            ],
        }
