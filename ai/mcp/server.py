"""MCP server exposing Shop Platform tools to AI clients (FastMCP).

Tools:
    - get_daily_revenue(date) — revenue for a specific date
    - get_top_customers(limit) — top customers by lifetime value
    - list_orders(limit, status) — recent orders
    - health_check() — API health

Usage:
    uv run mcp dev ai/mcp/server.py
    # or
    uv run python -m ai.mcp.server
"""

from __future__ import annotations

import os
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")

mcp = FastMCP("shop-platform")


async def _get(path: str, params: dict[str, Any] | None = None) -> str:
    """Call the FastAPI backend and return the response text."""
    async with httpx.AsyncClient(base_url=API_BASE, timeout=30.0) as client:
        try:
            r = await client.get(path, params=params or {})
            r.raise_for_status()
            return r.text
        except httpx.HTTPStatusError as e:
            return f"HTTP {e.response.status_code}: {e.response.text}"
        except httpx.ConnectError:
            return f"API unreachable at {API_BASE}. Is FastAPI running? (make api)"
        except Exception as e:  # noqa: BLE001
            return f"Error: {e}"


@mcp.tool()
async def get_daily_revenue(date: str) -> str:
    """Get daily revenue for a specific date.

    Args:
        date: Date in YYYY-MM-DD format.

    Returns:
        JSON with revenue_date, revenue (USD), order_count, unique_customers.
    """
    return await _get("/daily-revenue/", {"date": date})


@mcp.tool()
async def get_top_customers(limit: int = 10) -> str:
    """Get top N customers by lifetime value (LTV).

    Args:
        limit: Number of customers to return (1-100, default 10).

    Returns:
        JSON array with customer_id, lifetime_value, total_orders, segment.
    """
    return await _get("/top-customers/", {"limit": limit})


@mcp.tool()
async def list_orders(limit: int = 20, status: str | None = None) -> str:
    """List recent orders, optionally filtered by status.

    Args:
        limit: Number of orders to return (1-1000, default 20).
        status: Optional filter (pending, paid, shipped, returned, cancelled).

    Returns:
        JSON array with order_id, customer_id, total, status, ts.
    """
    params: dict[str, Any] = {"limit": limit}
    if status:
        params["status"] = status
    return await _get("/orders/", params)


@mcp.tool()
async def health_check() -> str:
    """Check if the Shop Platform API is alive."""
    return await _get("/health")


if __name__ == "__main__":
    mcp.run()
