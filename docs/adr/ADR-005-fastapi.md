# ADR-005: Use FastAPI for serving

## Context
Need HTTP API for BI tools and AI agents.

## Decision
FastAPI + Pydantic + Trino Python client.

## Consequences
+ Async, OpenAPI auto-docs
+ Type validation
+ Simple to test
- Python-only

## Alternatives
- Flask: no async
- Express: JS, different stack