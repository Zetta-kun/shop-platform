#!/usr/bin/env bash
# End-to-end pipeline — runs all steps sequentially.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "=== 1. Produce ==="
uv run python -m ingestion.kafka.producer.order_producer --count 3

echo "=== 2. Stream ==="
docker compose -f infrastructure/docker/docker-compose.yml exec -T spark-master \
  spark-submit --master spark://spark-master:7077 \
  /opt/spark-jobs/orders_stream.py

echo "=== 3. dbt run ==="
cd transformation/dbt && uv run dbt run --profiles-dir . && cd ../..

echo "=== 4. dbt test ==="
cd transformation/dbt && uv run dbt test --profiles-dir . && cd ../..

echo "=== 5. Quality ==="
uv run python quality/scripts/run_quality.py --output reports/

echo "=== ✅ Pipeline complete ==="
