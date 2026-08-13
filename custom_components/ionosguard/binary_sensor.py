"""Binary sensor platform for IONOSGuard."""

from __future__ import annotations

from datetime import datetime, timezone

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_EXPIRY_WARNING_DAYS, DOMAIN, OPT_EXPIRY_WARNING_DAYS
from .coordinator import IonosGuardCoordinator
from .models import DomainInfo


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up IONOSGuard binary sensors from a config entry."""
    coordinator: IonosGuardCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        DomainExpiringSoonBinarySensor(coordinator, entry, domain_id)
        for domain_id in coordinator.data.domains
    )


class DomainExpiringSoonBinarySensor(CoordinatorEntity[IonosGuardCoordinator], BinarySensorEntity):
    """On when a domain's expiration date is within the configured window."""

    _attr_has_entity_name = True
    _attr_translation_key = "expiring_soon"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: IonosGuardCoordinator, entry: ConfigEntry, domain_id: str) -> None:
        super().__init__(coordinator)
        self._domain_id = domain_id
        self._entry = entry
        self._attr_unique_id = f"{domain_id}_expiring_soon"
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
    def is_on(self) -> bool:
        domain = self._domain
        warning_days = self._entry.options.get(OPT_EXPIRY_WARNING_DAYS, DEFAULT_EXPIRY_WARNING_DAYS)
        days_left = (domain.expiration_date - datetime.now(timezone.utc)).days
        return days_left <= warning_days
