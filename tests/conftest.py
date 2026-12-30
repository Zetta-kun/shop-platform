"""Shared pytest fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture
def sample_order() -> dict:
    return {
        "order_id": "11111111-1111-1111-1111-111111111111",
        "customer_id": "c-001",
        "total": 99.5,
        "status": "paid",
        "ts": "2026-12-24T19:53:00Z",
    }
