"""Test contract YAML files load correctly."""

from __future__ import annotations

from pathlib import Path

import yaml

CONTRACTS_DIR = Path("quality/contracts")


def test_contracts_dir_exists() -> None:
    assert CONTRACTS_DIR.exists()
    contracts = list(CONTRACTS_DIR.glob("*.yaml"))
    assert len(contracts) >= 3


def test_orders_contract_schema() -> None:
    path = CONTRACTS_DIR / "orders.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["metadata"]["name"] == "orders"
    for field in ["order_id", "customer_id", "total", "status", "ts"]:
        assert field in data["schema"]["properties"]
