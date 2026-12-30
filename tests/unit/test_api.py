"""Test FastAPI response schemas."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from serving.api.main import RevenueResponse, TopCustomer


def test_revenue_response_schema() -> None:
    r = RevenueResponse(
        revenue_date="2026-12-24",
        revenue=449.37,
        order_count=3,
        unique_customers=3,
    )
    assert r.revenue == 449.37


def test_top_customer_schema() -> None:
    c = TopCustomer(
        customer_id="c-003",
        lifetime_value=406.33,
        total_orders=1,
        segment="medium",
    )
    assert c.segment in {"high", "medium", "low"}
