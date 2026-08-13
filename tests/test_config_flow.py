"""tests/test_config_flow.py"""

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ionosguard.const import CONF_API_PREFIX, CONF_API_SECRET, DOMAIN
from custom_components.ionosguard.client import IonosApiError, IonosAuthError


async def test_user_flow_creates_entry_on_success(hass) -> None:
    with patch(
        "custom_components.ionosguard.config_flow.DeveloperPortalClient"
    ) as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.async_list_domains = AsyncMock(return_value=["d1"])
        mock_client.async_list_dns_zones = AsyncMock(return_value=["z1"])
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_PREFIX: "prefix", CONF_API_SECRET: "secret"}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_API_PREFIX: "prefix", CONF_API_SECRET: "secret"}


async def test_user_flow_shows_invalid_auth_error(hass) -> None:
    with patch(
        "custom_components.ionosguard.config_flow.DeveloperPortalClient"
    ) as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.async_list_domains = AsyncMock(side_effect=IonosAuthError("bad key"))
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_PREFIX: "prefix", CONF_API_SECRET: "wrong"}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_shows_cannot_connect_error(hass) -> None:
    with patch(
        "custom_components.ionosguard.config_flow.DeveloperPortalClient"
    ) as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.async_list_domains = AsyncMock(side_effect=IonosApiError("boom"))
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_PREFIX: "prefix", CONF_API_SECRET: "secret"}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_shows_no_resources_found_error(hass) -> None:
    with patch(
        "custom_components.ionosguard.config_flow.DeveloperPortalClient"
    ) as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.async_list_domains = AsyncMock(return_value=[])
        mock_client.async_list_dns_zones = AsyncMock(return_value=[])
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_PREFIX: "prefix", CONF_API_SECRET: "secret"}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "no_resources_found"}


async def test_options_flow_saves_update_interval_and_expiry_warning(hass) -> None:
    from custom_components.ionosguard.const import (
        OPT_EXPIRY_WARNING_DAYS,
        OPT_UPDATE_INTERVAL_MINUTES,
    )
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(domain=DOMAIN, data={CONF_API_PREFIX: "prefix", CONF_API_SECRET: "secret"})
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {OPT_UPDATE_INTERVAL_MINUTES: 30, OPT_EXPIRY_WARNING_DAYS: 45},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {OPT_UPDATE_INTERVAL_MINUTES: 30, OPT_EXPIRY_WARNING_DAYS: 45}


async def test_reauth_flow_updates_credentials_and_aborts(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_API_PREFIX: "prefix", CONF_API_SECRET: "old-secret"})
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ionosguard.config_flow.DeveloperPortalClient"
    ) as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.async_list_domains = AsyncMock(return_value=["d1"])
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
            data=entry.data,
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_PREFIX: "prefix", CONF_API_SECRET: "new-secret"}
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data == {CONF_API_PREFIX: "prefix", CONF_API_SECRET: "new-secret"}
