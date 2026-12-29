# ADR-004: Use dbt for transformations

## Context
Need versioned, tested SQL transformations.

## Decision
dbt-core + dbt-trino (staging → intermediate → marts).

## Consequences
+ DAG via ref()
+ Tests (not_null, unique, relationships)
+ Docs + lineage
- Two-language (SQL + YAML)

## Alternatives
- Plain SQL scripts: no DAG, no tests
- Spark SQL: more code