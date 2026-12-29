# Service Level Objectives

## SLIs and SLOs

| SLI | SLO | Measurement |
|---|---|---|
| Freshness | ≤ 5 min p95 | max(ts) vs current_timestamp |
| Availability | 99.5% | FastAPI /health uptime |
| Query latency | ≤ 500 ms p95 | FastAPI request duration |
| Error budget | 3.6 h/month | 0.5% of monthly minutes |
| Data quality | ≥ 99% pass rate | Quality runner success ratio |

## Error Budget Policy

If error budget is exhausted:
1. Freeze non-critical deployments.
2. Investigate root cause via lineage + logs.
3. Post-mortem within 48 hours.
4. Add regression test.

## Monitoring

- Airflow DAG `shop_pipeline` runs hourly
- Quality runner checks 6 dimensions
- Grafana dashboard shows freshness, errors, quality, cost, SLO burn