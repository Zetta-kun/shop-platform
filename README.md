# Shop Platform — AI-Ready, Agentic Data Platform

[![CI](https://github.com/Zetta-kun/shop-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Zetta-kun/shop-platform/actions/workflows/ci.yml)
[![Docker](https://github.com/Zetta-kun/shop-platform/actions/workflows/docker.yml/badge.svg)](https://github.com/Zetta-kun/shop-platform/actions/workflows/docker.yml)

End-to-end data platform: **Kafka → Spark Structured Streaming → Apache Iceberg (MinIO) → Trino → dbt → FastAPI → MCP → RAG → Agents**.

## Architecture

Producer → Kafka → Spark → Iceberg (MinIO) → Trino → dbt → FastAPI
│
├─→ MCP server (AI tools)
├─→ Qdrant + Ollama (RAG)
├─→ Quality agent (anomaly detection)
└─→ Grafana dashboard
text


## Stack

| Layer | Technology |
|---|---|
| Ingestion | Kafka 3.9 (KRaft, dual listener) |
| Streaming | Spark 3.5.6 (Structured Streaming) |
| Storage | Apache Iceberg (REST catalog, persistent) + MinIO |
| Query | Trino |
| Transformation | dbt (5 models, 7 tests) |
| Quality | Contracts + validator + quality runner + LangChain agent |
| Orchestration | Airflow 2.9 (DAG: 6 tasks) |
| Serving | FastAPI + MCP server (FastMCP, 4 tools) |
| AI | Qdrant + Ollama (llama3.2, nomic-embed-text) + RAG |
| Observability | Grafana (5 panels) + GitHub Actions CI |
| Infra | Docker Compose |

## Quick Start

```bash
git clone https://github.com/Zetta-kun/shop-platform.git
cd shop-platform
cp .env.example .env
uv sync
docker compose -f infrastructure/docker/docker-compose.yml up -d
bash scripts/bootstrap.sh
make api      # separate terminal

What works

    ✅ Pipeline: Kafka → Spark → Iceberg → Trino

    ✅ dbt: staging → intermediate → marts (5 models, 7 tests)

    ✅ API: /health, /daily-revenue, /top-customers, /orders

    ✅ MCP: 4 tools for AI clients (Claude Desktop, Cursor)

    ✅ RAG: Qdrant + Ollama over 10 docs

    ✅ Quality agent: deterministic checks + alerts

    ✅ Airflow: hourly DAG with retry + SLA

    ✅ Grafana: 5-panel dashboard (first-load working)

    ✅ CI/CD: GitHub Actions (ruff, pytest, contracts, Docker build)

Known issues

    Freshness SLO currently breached (data is 5.67 days old)

    mypy has 13 errors (skipped in CI with || true)

Docs

    Architecture

    SLO

    Runbook

    ADRs

    CV