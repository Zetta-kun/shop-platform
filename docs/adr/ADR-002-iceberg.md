# ADR-002: Use Iceberg for lakehouse storage

## Context
Need ACID, time travel, schema evolution, vendor-neutral format.

## Decision
Apache Iceberg on MinIO with REST catalog (`tabulario/iceberg-rest`).

## Consequences
+ ACID transactions
+ Time travel (`VERSION AS OF`)
+ Schema evolution
- Hadoop catalog deprecated in Trino 2025+

## Alternatives
- Delta Lake: Databricks-centric
- Plain Parquet: no ACID, no time travel