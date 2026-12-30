# Service Level Objectives

## SLIs and SLOs

| SLI | SLO | Measurement |
|---|---|---|
| Freshness | ≤ 5 min p95 | `max(ts)` vs `current_timestamp` |
| Availability | 99.5% | FastAPI `/health` uptime |
| Query latency | ≤ 500 ms p95 | FastAPI request duration |
| Error budget | 3.6 h/month | 0.5% of monthly minutes |
| Data quality | ≥ 99% pass rate | Quality runner success ratio |

## Current state (Phase 4)

| SLI | Current | SLO | Status |
|---|---|---|---|
| Freshness | 5.67 days | 5 min | ❌ Breached (data stale) |
| Availability | 100% | 99.5% | ✅ Met |
| Quality (pass rate) | 75% (3/4) | 99% | ❌ Breached (freshness) |

## Error Budget Policy

If error budget is exhausted:
1. Freeze non-critical deployments.
2. Investigate root cause via lineage + logs.
3. Post-mortem within 48 hours.
4. Add regression test.

## Monitoring

- **Grafana**: `http://localhost:3000` (admin/admin) — 5 panels
- **Airflow**: `http://localhost:8081` (admin/admin) — DAG `shop_pipeline`
- **MCP Inspector**: `http://localhost:6274` — 4 tools
- **CI**: GitHub Actions — every PR/push
