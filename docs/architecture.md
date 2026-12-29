# Shop Platform — Architecture

## Overview

End-to-end data platform for e-commerce order events.

Producer → Kafka → Spark Streaming → Iceberg (MinIO) → Trino → dbt → FastAPI


## Layers

1. **Ingestion** — Kafka (KRaft, dual listener: `kafka:9092` container, `localhost:29092` host)
2. **Streaming** — Spark Structured Streaming (Kafka → Iceberg, `availableNow` trigger)
3. **Storage** — Apache Iceberg on MinIO (S3-compatible), REST catalog at `iceberg-rest:8181`
4. **Query** — Trino SQL over Iceberg (`localhost:8085`)
5. **Transformation** — dbt (staging → intermediate → marts)
6. **Serving** — FastAPI (`localhost:8000`)
7. **AI** — Qdrant (vector DB) + Ollama (local LLM) + RAG + MCP

## Data Flow

1. Producer sends JSON events to Kafka topic `orders` (3 partitions)
2. Spark reads Kafka → parses JSON → writes to `shop.db.orders` (Iceberg)
3. Trino queries Iceberg via `iceberg` catalog
4. dbt builds `staging` → `intermediate` → `marts` schemas
5. FastAPI serves `/daily-revenue`, `/top-customers`, `/orders`
6. RAG indexes docs in Qdrant; MCP exposes tools to AI agents

## Ports

| Service | Port |
|---|---|
| Kafka | 9092 (container), 29092 (host) |
| Kafka UI | 8080 |
| MinIO | 9000 (API), 9001 (UI) |
| Iceberg REST | 8181 |
| Spark Master | 7077, 8088 (UI) |
| Trino | 8085 |
| FastAPI | 8000 |
| Airflow UI | 8081 |
| Qdrant | 6333, 6334 |
| Ollama | 11434 |