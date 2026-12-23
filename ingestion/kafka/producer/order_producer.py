"""Produce synthetic order events to Kafka."""

from __future__ import annotations

import argparse
import json
import os
import random
import uuid
from datetime import datetime, timezone

from confluent_kafka import Producer
from dotenv import load_dotenv

load_dotenv()

BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPIC = os.getenv("KAFKA_TOPIC_ORDERS", "orders")
CUSTOMERS = [f"c-{i:03d}" for i in range(1, 11)]
STATUSES = ["pending", "paid", "paid", "paid", "shipped"]


def make_event() -> dict:
    return {
        "order_id": str(uuid.uuid4()),
        "customer_id": random.choice(CUSTOMERS),
        "total": round(random.uniform(10.0, 500.0), 2),
        "status": random.choice(STATUSES),
        "ts": datetime.now(timezone.utc).isoformat(),
    }


def produce(count: int = 1) -> None:
    producer = Producer({"bootstrap.servers": BOOTSTRAP})
    for i in range(count):
        e = make_event()
        producer.produce(TOPIC, key=e["order_id"], value=json.dumps(e))
        producer.poll(0)
        print(f"Sent [{i + 1}/{count}] {e['order_id'][:8]}... ${e['total']} {e['status']}")
    producer.flush()
    print(f"Produced {count} event(s) to '{TOPIC}'")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=1)
    args = p.parse_args()
    produce(args.count)


if __name__ == "__main__":
    main()