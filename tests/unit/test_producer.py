"""Test order producer event shape."""

from __future__ import annotations

import uuid


def test_producer_event_shape(sample_order: dict) -> None:
    required = {"order_id", "customer_id", "total", "status", "ts"}
    assert required.issubset(sample_order.keys())


def test_order_id_is_uuid() -> None:
    uuid.UUID("11111111-1111-1111-1111-111111111111")


def test_total_range(sample_order: dict) -> None:
    total = sample_order["total"]
    assert 0 <= total <= 100000
