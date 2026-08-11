"""Constants for IONOSGuard."""

from __future__ import annotations

DOMAIN = "ionosguard"

CONF_API_PREFIX = "api_prefix"
CONF_API_SECRET = "api_secret"

OPT_UPDATE_INTERVAL_MINUTES = "update_interval_minutes"
DEFAULT_UPDATE_INTERVAL_MINUTES = 60

OPT_EXPIRY_WARNING_DAYS = "expiry_warning_days"
DEFAULT_EXPIRY_WARNING_DAYS = 30

SERVICE_DNS_ADD_RECORD = "dns_add_record"
SERVICE_DNS_UPDATE_RECORD = "dns_update_record"
SERVICE_DNS_DELETE_RECORD = "dns_delete_record"
SERVICE_FORCE_REFRESH = "force_refresh"
