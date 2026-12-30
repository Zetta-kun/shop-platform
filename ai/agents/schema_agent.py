"""Schema evolution agent.

Reads recent Kafka events, compares with contracts, detects new columns,
updates contracts, and prepares PR.

Usage:
    uv run python -m ai.agents.schema_agent --dry-run
    uv run python -m ai.agents.schema_agent --apply
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml
from confluent_kafka import OFFSET_BEGINNING, Consumer, KafkaError, TopicPartition

CONTRACTS_DIR = Path("quality/contracts")
BOOTSTRAP = "localhost:29092"
TOPIC = "orders"


def read_recent_events(limit: int = 50) -> list[dict]:
    """Read last N events from Kafka using assign() (no consumer group).

    assign() connects directly to partitions — no group coordination,
    no rebalance delay. Much faster and more reliable than subscribe().
    """
    consumer = Consumer({
        "bootstrap.servers": BOOTSTRAP,
        "group.id": "schema-agent-reader",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })

    # Discover partitions
    metadata = consumer.list_topics(topic=TOPIC, timeout=10)
    if TOPIC not in metadata.topics:
        consumer.close()
        raise RuntimeError(f"Topic '{TOPIC}' not found in Kafka")

    partitions = [
        TopicPartition(TOPIC, p.id, OFFSET_BEGINNING)
        for p in metadata.topics[TOPIC].partitions.values()
    ]
    print(f"   Partitions: {[p.partition for p in partitions]}")

    # Assign and seek to beginning
    consumer.assign(partitions)

    events: list[dict] = []
    idle_polls = 0
    try:
        while len(events) < limit and idle_polls < 3:
            msg = consumer.poll(timeout=2.0)
            if msg is None:
                idle_polls += 1
                continue
            idle_polls = 0

            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    idle_polls += 1
                    continue
                print(f"❌ Consumer error: {msg.error()}")
                break

            try:
                events.append(json.loads(msg.value().decode("utf-8")))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
    finally:
        consumer.close()

    return events


def load_contract(name: str) -> tuple[Path, dict]:
    path = CONTRACTS_DIR / f"{name}.yaml"
    return path, yaml.safe_load(path.read_text(encoding="utf-8"))


def detect_new_columns(events: list[dict], contract: dict) -> dict[str, dict]:
    """Detect columns present in events but not in contract."""
    known = set(contract["schema"]["properties"].keys())
    new_cols: dict[str, dict] = {}

    for event in events:
        for key, value in event.items():
            if key not in known and key not in new_cols:
                # Infer type
                if isinstance(value, bool):
                    col_type = "boolean"
                elif isinstance(value, int):
                    col_type = "integer"
                elif isinstance(value, float):
                    col_type = "number"
                else:
                    col_type = "string"
                new_cols[key] = {"type": col_type}

    return new_cols


def update_contract(name: str, new_columns: dict[str, dict]) -> None:
    path, contract = load_contract(name)
    for col, spec in new_columns.items():
        contract["schema"]["properties"][col] = spec
    path.write_text(yaml.dump(contract, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"✅ Updated {path}")


def create_branch_and_commit(contract_name: str, new_columns: list[str]) -> str:
    branch = f"schema-evolution/{contract_name}-{new_columns[0]}-{len(new_columns)}cols"

    try:
        subprocess.run(["git", "checkout", "-b", branch], check=True, capture_output=True)
    except subprocess.CalledProcessError:
        subprocess.run(["git", "checkout", branch], check=True, capture_output=True)

    subprocess.run(["git", "add", str(CONTRACTS_DIR / f"{contract_name}.yaml")], check=True)
    subprocess.run(
        [
            "git", "commit", "-m",
            (
                f"feat(schema): add {len(new_columns)} column(s) to {contract_name} contract\n\n"
                f"Columns: {', '.join(new_columns)}\n"
                f"Detected by schema evolution agent\n"
            ),
        ],
        check=True,
    )
    return branch


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()

    if not (args.dry_run or args.apply):
        parser.error("Specify --dry-run or --apply")

    print(f"📖 Reading up to {args.limit} events from Kafka...")
    events = read_recent_events(args.limit)
    print(f"   Read {len(events)} event(s)")

    if not events:
        print("⚠️  No events found")
        return 0

    print("\n🔍 Checking schema...")
    _, contract = load_contract("orders")
    new_cols = detect_new_columns(events, contract)

    if not new_cols:
        print("✅ No new columns detected")
        return 0

    print(f"\n🆕 New columns detected: {list(new_cols.keys())}")
    for col, spec in new_cols.items():
        print(f"   - {col}: {spec}")

    if args.dry_run:
        print("\n🔍 Dry-run — no changes applied")
        return 0

    print("\n✏️  Updating contract...")
    update_contract("orders", new_cols)

    print("\n🌿 Creating git branch + commit...")
    branch = create_branch_and_commit("orders", list(new_cols.keys()))
    print(f"✅ Branch: {branch}")

    print("\n📝 Next steps (manual):")
    print(f"   1. Review:  git diff main..{branch} -- quality/contracts/orders.yaml")
    print(f"   2. Push:    git push -u origin {branch}")
    print(f"   3. PR:      gh pr create --title 'schema: add {list(new_cols.keys())}' --body '...'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
