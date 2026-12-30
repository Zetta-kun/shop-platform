"""Shop Platform API — querying Iceberg via Trino."""

from __future__ import annotations

import os
from datetime import date
from typing import Any

import trino
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

TRINO_HOST = os.getenv("TRINO_HOST", "localhost")
TRINO_PORT = int(os.getenv("TRINO_PORT", "8085"))
TRINO_USER = os.getenv("TRINO_USER", "admin")
TRINO_CATALOG = os.getenv("TRINO_CATALOG", "iceberg")
TRINO_SCHEMA = os.getenv("TRINO_SCHEMA", "marts")


def _query(sql: str, params: tuple | None = None) -> tuple[list[str], list[tuple]]:
    conn = trino.dbapi.connect(
        host=TRINO_HOST,
        port=TRINO_PORT,
        user=TRINO_USER,
        catalog=TRINO_CATALOG,
        schema=TRINO_SCHEMA,
    )
    cur = conn.cursor()
    try:
        cur.execute(sql, params or ())
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        return cols, rows
    finally:
        cur.close()
        conn.close()


app = FastAPI(title="Shop Platform API", version="0.1.0")


class RevenueResponse(BaseModel):
    revenue_date: str
    revenue: float
    order_count: int
    unique_customers: int


class TopCustomer(BaseModel):
    customer_id: str
    lifetime_value: float
    total_orders: int
    segment: str


@app.get("/health")
async def health() -> dict[str, Any]:
    try:
        _, rows = _query("SELECT 1")
        return {"status": "ok", "trino": "reachable", "result": rows[0][0]}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"Trino unreachable: {e}")


@app.get("/daily-revenue/", response_model=RevenueResponse)
async def get_daily_revenue(
    date_str: str = Query(..., alias="date", description="YYYY-MM-DD"),
) -> RevenueResponse:
    try:
        target = date.fromisoformat(date_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date (YYYY-MM-DD)")

    cols, rows = _query(
        """
        SELECT revenue_date, revenue, order_count, unique_customers
        FROM mart_daily_revenue
        WHERE revenue_date = ?
        """,
        (target,),
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"No data for {date_str}")
    r = dict(zip(cols, rows[0]))
    return RevenueResponse(
        revenue_date=str(r["revenue_date"]),
        revenue=float(r["revenue"]),
        order_count=int(r["order_count"]),
        unique_customers=int(r["unique_customers"]),
    )


@app.get("/top-customers/", response_model=list[TopCustomer])
async def get_top_customers(limit: int = Query(10, ge=1, le=100)) -> list[TopCustomer]:
    cols, rows = _query(  # noqa: RUF059
        f"SELECT customer_id, lifetime_value, total_orders, segment "
        f"FROM mart_customer_ltv ORDER BY lifetime_value DESC LIMIT {limit}"
    )
    return [
        TopCustomer(
            customer_id=r[0],
            lifetime_value=float(r[1]),
            total_orders=int(r[2]),
            segment=r[3],
        )
        for r in rows
    ]


@app.get("/orders/")
async def list_orders(
    limit: int = Query(20, ge=1, le=1000),
    status: str | None = Query(None),
) -> list[dict]:
    if status:
        cols, rows = _query(
            f"SELECT order_id, customer_id, total, status, ts "
            f"FROM db.orders WHERE status = ? ORDER BY ts DESC LIMIT {limit}",
            (status,),
        )
    else:
        cols, rows = _query(
            f"SELECT order_id, customer_id, total, status, ts "
            f"FROM db.orders ORDER BY ts DESC LIMIT {limit}"
        )
    return [dict(zip(cols, r)) for r in rows]
