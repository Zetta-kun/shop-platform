
---

## 📄 `docs/adr/ADR-001-kafka.md`

```markdown
# ADR-001: Use Kafka for event ingestion

## Context
Ingest 500K orders/day + 2M clicks/day, with replay for backfills.

## Decision
Apache Kafka (KRaft mode) with dual listener (9092 container, 29092 host).

## Consequences
+ Replay: events retained on disk
+ Decoupling: producers/consumers scale independently
- Operational complexity: broker management

## Alternatives
- RabbitMQ: no replay
- AWS Kinesis: vendor lock-in