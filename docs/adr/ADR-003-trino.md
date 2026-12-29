# ADR-003: Use Trino for SQL queries

## Context
Analysts need SQL over Iceberg without copying data.

## Decision
Trino with Iceberg REST catalog connector.

## Consequences
+ SQL over lake
+ Fast queries (predicate pushdown)
+ Federation (multiple sources)
- Fail-fast on bad config (empty properties file → Exit 100)

## Alternatives
- Spark SQL: slower for interactive
- Presto: Trino fork, older