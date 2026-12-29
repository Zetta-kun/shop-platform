## 📄 `docs/demo.md`

```markdown
# Demo Script (2-3 minutes)

## Setup

```bash
docker compose -f infrastructure/docker/docker-compose.yml up -d
cp .env.example .env
uv sync

Flow

    Show services: docker compose ps — all Up

    Produce events: uv run python -m ingestion.kafka.producer.order_producer --count 5

    Stream: spark-submit /opt/spark-jobs/orders_stream.py

    Query: docker exec shop-trino trino --execute "SELECT count(*) FROM iceberg.db.orders"

    dbt: cd transformation/dbt && uv run dbt run

    API: curl localhost:8000/daily-revenue/?date=2026-12-22

    Airflow: localhost:8081 (admin/admin)

    RAG: uv run python -m ai.rag.ask "What is the SLO?"

    MCP: Claude Desktop → get_revenue tool