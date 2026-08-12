"""Pytest configuration for IONOSGuard tests."""

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from pytest_homeassistant_custom_component.common import (
    MockModule,
    mock_integration,
)

from custom_components.ionosguard.config_flow import IonosGuardConfigFlow


@pytest.fixture(autouse=True)
def setup_mock_ionosguard_integration(hass):
    """Set up the mocked IONOSGuard integration for each test."""
    # Register the config flow directly in the HANDLERS dict
    original_handler = config_entries.HANDLERS.get("ionosguard")
    config_entries.HANDLERS["ionosguard"] = IonosGuardConfigFlow

    # Register the integration
    mock_integration(
        hass,
        MockModule(
            "ionosguard",
            async_setup=lambda hass, config: True,
            async_setup_entry=lambda hass, entry: True,
        ),
    )

    # Patch the loader to allow importing the config_flow "platform" (which is not actually a platform)
    # by providing the module directly
    with patch("homeassistant.loader.Integration._load_platform") as mock_load_platform:
        mock_load_platform.return_value = None
        yield

    # Clean up
    config_entries.HANDLERS.pop("ionosguard", None)
    if original_handler:
        config_entries.HANDLERS["ionosguard"] = original_handler
