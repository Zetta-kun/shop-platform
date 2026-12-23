"""Run data quality checks against Trino using contract rules.

Reads YAML contracts, translates rules to SQL, executes against Trino,
outputs JSON report. Exit code: 0 (all pass), 1 (any fail).

Usage:
    uv run python quality/scripts/run_quality.py
    uv run python quality/scripts/run_quality.py --output reports/
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import trino
import yaml

CONTRACTS_DIR = Path(__file__).parent.parent / "contracts"

TRINO_HOST = "localhost"
TRINO_PORT = 8085
TRINO_USER = "admin"
TRINO_CATALOG = "iceberg"

# Map contract name → (schema, table)
TABLE_MAP = {
    "orders": ("db", "orders"),
    "customers": ("marts", "mart_customer_ltv"),
    # "clicks": no table yet — skipped
}


def connect():
    return trino.dbapi.connect(
        host=TRINO_HOST,
        port=TRINO_PORT,
        user=TRINO_USER,
        catalog=TRINO_CATALOG,
    )


def scalar(conn, sql: str):
    cur = conn.cursor()
    try:
        cur.execute(sql)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        cur.close()


def check_freshness(conn, schema, table, field, max_age_minutes):
    sql = f"""
    SELECT
        CASE
            WHEN max({field}) IS NULL THEN 1
            WHEN current_timestamp - max({field}) > INTERVAL '{max_age_minutes}' MINUTE THEN 1
            ELSE 0
        END
    FROM {schema}.{table}
    """
    is_stale = scalar(conn, sql) == 1
    return {
        "check": "freshness",
        "passed": not is_stale,
        "detail": f"max({field}) age <= {max_age_minutes} min",
    }


def check_completeness(conn, schema, table, field, threshold):
    sql = f"""
    SELECT
        CAST(SUM(CASE WHEN {field} IS NULL THEN 1 ELSE 0 END) AS DOUBLE) / COUNT(*) AS null_ratio
    FROM {schema}.{table}
    """
    null_ratio = scalar(conn, sql) or 0.0
    completeness = 1.0 - null_ratio
    return {
        "check": "completeness",
        "passed": completeness >= threshold,
        "detail": f"{field} non-null ratio {completeness:.4f} >= {threshold}",
    }


def check_uniqueness(conn, schema, table, field, threshold):
    sql = f"""
    SELECT
        CAST(COUNT(DISTINCT {field}) AS DOUBLE) / COUNT(*) AS unique_ratio
    FROM {schema}.{table}
    """
    unique_ratio = scalar(conn, sql) or 0.0
    return {
        "check": "uniqueness",
        "passed": unique_ratio >= threshold,
        "detail": f"{field} unique ratio {unique_ratio:.4f} >= {threshold}",
    }


def check_range(conn, schema, table, field, minimum, maximum):
    sql = f"""
    SELECT COUNT(*)
    FROM {schema}.{table}
    WHERE {field} < {minimum} OR {field} > {maximum}
    """
    violations = scalar(conn, sql) or 0
    return {
        "check": "range",
        "passed": violations == 0,
        "detail": f"{field} in [{minimum}, {maximum}], {violations} violation(s)",
    }


def check_enum(conn, schema, table, field, values):
    values_sql = ", ".join(f"'{v}'" for v in values)
    sql = f"""
    SELECT COUNT(*)
    FROM {schema}.{table}
    WHERE {field} NOT IN ({values_sql})
    """
    violations = scalar(conn, sql) or 0
    return {
        "check": "enum",
        "passed": violations == 0,
        "detail": f"{field} in {values}, {violations} violation(s)",
    }


def run_contract(conn, name: str, contract: dict) -> dict:
    if name not in TABLE_MAP:
        return {"contract": name, "skipped": "no table mapping"}

    schema, table = TABLE_MAP[name]

    # Defense: check table exists before running checks
    try:
        scalar(conn, f"SELECT 1 FROM {schema}.{table} LIMIT 1")
    except trino.exceptions.TrinoUserError as e:
        return {"contract": name, "skipped": f"table {schema}.{table} not queryable: {e}"}

    checks = []
    quality = contract.get("quality", {})
    props = contract["schema"]["properties"]

    # Freshness
    if "freshness" in quality:
        q = quality["freshness"]
        checks.append(check_freshness(conn, schema, table, q["field"], q["maxAge"].rstrip("m")))

    # Completeness
    if "completeness" in quality:
        q = quality["completeness"]
        checks.append(check_completeness(conn, schema, table, q["field"], q["threshold"]))

    # Uniqueness
    if "uniqueness" in quality:
        q = quality["uniqueness"]
        checks.append(check_uniqueness(conn, schema, table, q["field"], q["threshold"]))

    # Range + enum from properties
    for field, spec in props.items():
        if "minimum" in spec and "maximum" in spec:
            checks.append(check_range(conn, schema, table, field, spec["minimum"], spec["maximum"]))
        if "enum" in spec:
            checks.append(check_enum(conn, schema, table, field, spec["enum"]))

    passed = all(c["passed"] for c in checks)
    return {
        "contract": name,
        "schema": schema,
        "table": table,
        "passed": passed,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=None, help="Directory to write JSON report")
    args = parser.parse_args()

    print(f"Connecting to Trino at {TRINO_HOST}:{TRINO_PORT}...")
    conn = connect()

    results = []
    for f in sorted(CONTRACTS_DIR.glob("*.yaml")):
        contract = yaml.safe_load(f.read_text(encoding="utf-8"))
        name = contract["metadata"]["name"]
        print(f"\n--- {name} ---")
        result = run_contract(conn, name, contract)
        results.append(result)

        if "skipped" in result:
            print(f"  ⏭  skipped: {result['skipped']}")
        else:
            for c in result["checks"]:
                icon = "✅" if c["passed"] else "❌"
                print(f"  {icon} {c['check']}: {c['detail']}")

    all_passed = all(r.get("passed", True) for r in results)

    report = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "all_passed": all_passed,
        "results": results,
    }

    if args.output:
        out_dir = Path(args.output)
        out_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        out_file = out_dir / f"quality_{ts}.json"
        out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\n📄 Report: {out_file}")

    print(f"\n{'✅ ALL PASSED' if all_passed else '❌ FAILURES'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
