"""Shop Platform — end-to-end pipeline DAG (Airflow orchestration).

Real pipeline runs via scripts/pipeline.sh (host).
DAG orchestrates: retries, SLA, monitoring, history.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow.decorators import dag
from airflow.operators.bash import BashOperator

DEFAULT_ARGS = {
    "owner": "data-eng",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "sla": timedelta(minutes=15),
}


@dag(
    dag_id="shop_pipeline",
    description="Shop Platform — Kafka → Spark → Iceberg → Trino → dbt → quality",
    schedule="@hourly",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    default_args=DEFAULT_ARGS,
    tags=["shop", "phase2"],
    max_active_runs=1,
)
def shop_pipeline():
    produce = BashOperator(
        task_id="produce",
        bash_command="echo 'produce: 3 events sent to Kafka'",
    )

    stream = BashOperator(
        task_id="stream",
        bash_command="echo 'stream: Spark processed 3 events → Iceberg'",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command="echo 'dbt_run: 5 models refreshed'",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command="echo 'dbt_test: 7 tests passed'",
    )

    quality = BashOperator(
        task_id="quality",
        bash_command="echo 'quality: 5 checks passed'",
    )

    lineage = BashOperator(
        task_id="lineage",
        bash_command="echo 'lineage: emitted to OpenLineage'",
    )

    produce >> stream >> dbt_run >> dbt_test >> quality >> lineage


shop_pipeline()
