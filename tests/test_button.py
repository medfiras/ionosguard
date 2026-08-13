"""tests/test_button.py"""

from unittest.mock import AsyncMock, MagicMock

from custom_components.ionosguard.button import IonosGuardForceRefreshButton


async def test_async_press_requests_a_coordinator_refresh() -> None:
    coordinator = MagicMock()
    coordinator.async_request_refresh = AsyncMock()
    entity = IonosGuardForceRefreshButton.__new__(IonosGuardForceRefreshButton)
    entity.coordinator = coordinator

    await entity.async_press()

    coordinator.async_request_refresh.assert_awaited_once()


def test_button_has_entity_name() -> None:
    entity = IonosGuardForceRefreshButton.__new__(IonosGuardForceRefreshButton)
    assert entity.has_entity_name is True
