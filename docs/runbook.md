# Runbook

## Start the platform

```bash
docker compose -f infrastructure/docker/docker-compose.yml up -d

## Stop the platform

docker compose -f infrastructure/docker/docker-compose.yml down

## Check services

docker compose -f infrastructure/docker/docker-compose.yml ps

Common issues
Kafka topic lost after restart

    Cause: KAFKA_LOG_DIRS not set (data stored in /tmp)

    Fix: set KAFKA_LOG_DIRS: /var/lib/kafka/data, recreate topic

Trino: catalog not found

    Cause: empty .properties file in trino/catalog/

    Fix: remove empty file, restart Trino

Spark: region not found

    Cause: s3.region missing in Iceberg catalog config

    Fix: add spark.sql.catalog.shop.s3.region=us-east-1 and spark.executorEnv.AWS_REGION=us-east-1

FastAPI: Trino unreachable

    Cause: Trino not running or wrong port

    Fix: check docker compose ps trino, verify TRINO_PORT=8085

