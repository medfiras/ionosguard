# IONOSGuard

Home Assistant (HACS) integration for the IONOS Developer Portal API:
domain expiration monitoring and active DNS record management.

## Scope

Covers the IONOS Developer Portal API only (Domains + DNS, a single API
key). IONOS Cloud (VMs, managed databases, Certificate Manager, etc.) is
a separate product with its own authentication and is not covered.

Domain renewal is not available: the Developer Portal API has no such
action (confirmed against the live API and its documented route list).

## Entities

### Sensors

| Entity | Description | Unit |
|---|---|---|
| Expiration date | Domain expiration date | — |
| Record count | Number of DNS records in a zone | — |

The expiration date sensor also carries these attributes: `tld`,
`auto_renew`, `transfer_lock`, `cancel_on_expire`, `dnssec_enabled`,
`domain_type`, `statuses`.

### Binary sensors

| Entity | Description |
|---|---|
| Expiring soon | On when a domain's expiration date is within the configured warning window (default 30 days) |

## Installation

### Via HACS

1. HACS > Integrations > ⋮ > Custom repositories > add this repository
2. Install "IONOSGuard"
3. Restart Home Assistant
4. Settings > Devices & services > Add integration > IONOSGuard

### Manual

Copy `custom_components/ionosguard` into your HA configuration's
`custom_components` folder, then restart.

## Configuration

The config flow asks for your IONOS API Public Prefix and Secret
(create these at developer.hosting.ionos.com). Refresh frequency and the
expiry warning threshold are configurable afterwards from Settings >
Devices & services > IONOSGuard > Configure.

## Services

- `ionosguard.dns_add_record`
- `ionosguard.dns_update_record`
- `ionosguard.dns_delete_record`
- `ionosguard.force_refresh`

## License

Apache-2.0.
