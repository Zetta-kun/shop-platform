"""Quality agent — deterministic checks + LLM interpretation.

Checks run deterministically via Trino (reliable).
LLM (llama3.2:3b) only interprets results and suggests alerts.
Works with small models because the LLM's task is just JSON output.

Usage:
    uv run python -m ai.agents.quality_agent
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone

import httpx
import trino

TRINO_HOST = os.getenv("TRINO_HOST", "localhost")
TRINO_PORT = int(os.getenv("TRINO_PORT", "8085"))
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")


def _humanize_seconds(seconds: int) -> str:
    """Convert seconds to human-readable format."""
    if seconds < 60:
        return f"{seconds}s"
    minutes, sec = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {sec}s"
    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        return f"{hours}h {minutes}m"
    days, hours = divmod(hours, 24)
    return f"{days}d {hours}h"


def _trino_query(sql: str) -> list[dict]:
    conn = trino.dbapi.connect(
        host=TRINO_HOST, port=TRINO_PORT, user="admin",
        catalog="iceberg", schema="marts",
    )
    cur = conn.cursor()
    try:
        cur.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in rows]
    finally:
        cur.close()
        conn.close()


def run_checks() -> dict:
    """Run all 4 quality checks deterministically. Return results dict."""
    results = {}

    # 1. Freshness — boolean + age in seconds
    rows = _trino_query("""
        SELECT
            max(ts) as latest_ts,
            CASE
                WHEN max(ts) IS NULL THEN false
                WHEN current_timestamp - max(ts) > INTERVAL '5' MINUTE THEN false
                ELSE true
            END as is_fresh,
            cast(date_diff('second', max(ts), current_timestamp) as bigint) as age_seconds
        FROM db.orders
    """)
    r = rows[0]
    age_seconds = int(r["age_seconds"] or 0)
    results["freshness"] = {
        "passed": bool(r["is_fresh"]),
        "latest_ts": str(r["latest_ts"]),
        "age_seconds": age_seconds,
        "age_human": _humanize_seconds(age_seconds),
        "slo": "5 minutes",
    }

    # 2. Nulls
    rows = _trino_query("""
        SELECT
            count(*) FILTER (WHERE order_id IS NULL) as null_order_id,
            count(*) FILTER (WHERE customer_id IS NULL) as null_customer_id,
            count(*) FILTER (WHERE total IS NULL) as null_total,
            count(*) FILTER (WHERE status IS NULL) as null_status
        FROM db.orders
    """)
    r = rows[0]
    total_nulls = sum(int(v) for v in r.values())
    results["nulls"] = {
        "passed": total_nulls == 0,
        "total": total_nulls,
        "details": {k: int(v) for k, v in r.items()},
    }

    # 3. Range
    rows = _trino_query("""
        SELECT
            count(*) FILTER (WHERE total < 0) as negative_totals,
            count(*) FILTER (WHERE total > 100000) as huge_totals
        FROM db.orders
    """)
    r = rows[0]
    total_range = sum(int(v) for v in r.values())
    results["range"] = {
        "passed": total_range == 0,
        "total": total_range,
        "details": {k: int(v) for k, v in r.items()},
    }

    # 4. Duplicates
    rows = _trino_query("""
        SELECT count(*) as duplicate_count
        FROM (SELECT order_id FROM db.orders GROUP BY order_id HAVING count(*) > 1) t
    """)
    dup = int(rows[0]["duplicate_count"])
    results["duplicates"] = {
        "passed": dup == 0,
        "count": dup,
    }

    return results


def compute_alerts(results: dict) -> list[str]:
    """Deterministically compute alerts ONLY for failed checks.

    This is the source of truth — LLM cannot add spurious alerts.
    """
    alerts: list[str] = []

    if not results["freshness"]["passed"]:
        alerts.append(
            f"Freshness SLO violated: latest order is {results['freshness']['age_human']} old "
            f"(SLO: {results['freshness']['slo']})"
        )

    if not results["nulls"]["passed"]:
        alerts.append(
            f"Null values detected: {results['nulls']['total']} nulls in critical columns "
            f"({results['nulls']['details']})"
        )

    if not results["range"]["passed"]:
        alerts.append(
            f"Range violation: {results['range']['total']} rows with total < 0 or > 100000 "
            f"({results['range']['details']})"
        )

    if not results["duplicates"]["passed"]:
        alerts.append(
            f"Duplicates detected: {results['duplicates']['count']} duplicate order_ids"
        )

    return alerts


def compute_summary(results: dict) -> str:
    """Build a deterministic one-line summary (no LLM)."""
    passed = [k for k, v in results.items() if v["passed"]]
    failed = [k for k, v in results.items() if not v["passed"]]

    if not failed:
        return f"All {len(passed)} checks passed: {', '.join(passed)}."
    if not passed:
        return f"All {len(failed)} checks failed: {', '.join(failed)}."
    return f"{len(passed)} passed ({', '.join(passed)}), {len(failed)} failed ({', '.join(failed)})."


def send_alert(message: str) -> None:
    ts = datetime.now(timezone.utc).isoformat()
    print(f"\n🚨 ALERT [{ts}]: {message}\n")


def main() -> None:
    print("🤖 Quality agent starting...\n")

    print("1️⃣  Running deterministic quality checks...")
    results = run_checks()
    for name, r in results.items():
        icon = "✅" if r["passed"] else "❌"
        print(f"   {icon} {name}: passed={r['passed']}")

    alerts = compute_alerts(results)

    if not alerts:
        print("\n✅ All checks passed. No alerts needed.")
        return

    print(f"\n2️⃣  Deterministic alerts: {len(alerts)}")
    for i, a in enumerate(alerts, 1):
        print(f"   {i}. {a}")

    summary = compute_summary(results)
    print(f"\n📋 Summary: {summary}")

    print(f"\n4️⃣  Sending {len(alerts)} alert(s)...")
    for a in alerts:
        send_alert(a)

    print("=" * 60)
    print("Agent complete.")
    print("=" * 60)


if __name__ == "__main__":
    main()
