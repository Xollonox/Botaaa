"""Regressions for MarketService JSON-mirror mutations.

`ensure_market_structure` mutates in place and returns None. Chaining a
subscript onto its return value raised TypeError, breaking every owner
market command that wrote through to the JSON mirror.
"""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import AsyncMock

from bot.data.defaults import build_default_data
from bot.services.market_service import MarketService


class _FakeStorage:
    """Runs the mutation against a real data dict, like the live lock does."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data

    async def with_lock(self, fn: Any) -> Any:
        return fn(self.data)


def _service(data: dict[str, Any]) -> MarketService:
    repo = AsyncMock()
    return MarketService(repo, _FakeStorage(data))


def test_set_enabled_writes_through_to_json_mirror() -> None:
    data = build_default_data()
    service = _service(data)

    asyncio.run(service.set_enabled(False))

    assert data["market"]["settings"]["enabled"] is False
    service.repo.update_setting.assert_awaited_once_with("enabled", False)


def test_set_fee_percent_writes_through_to_json_mirror() -> None:
    data = build_default_data()
    service = _service(data)

    asyncio.run(service.set_fee_percent(12))

    assert data["market"]["settings"]["fee_percent"] == 12


def test_set_max_listings_writes_through_to_json_mirror() -> None:
    data = build_default_data()
    service = _service(data)

    asyncio.run(service.set_max_listings(25))

    assert data["market"]["settings"]["max_listings_per_user"] == 25


def test_settings_writes_rebuild_a_missing_market_block() -> None:
    data = build_default_data()
    data.pop("market", None)
    service = _service(data)

    asyncio.run(service.set_fee_percent(7))

    assert data["market"]["settings"]["fee_percent"] == 7


def test_remove_store_item_drops_the_item_from_the_json_mirror() -> None:
    data = build_default_data()
    data["market"]["store"]["items"]["Daniel Park"] = {"price": 100, "stock": 1, "enabled": True}
    service = _service(data)
    service.repo.remove_store_item = AsyncMock()

    asyncio.run(service.remove_store_item("Daniel Park"))

    assert "Daniel Park" not in data["market"]["store"]["items"]


def test_remove_store_item_is_a_noop_for_an_absent_item() -> None:
    data = build_default_data()
    service = _service(data)
    service.repo.remove_store_item = AsyncMock()

    asyncio.run(service.remove_store_item("Nobody"))

    assert data["market"]["store"]["items"] == {}
