# ADR-006: Expose tools via MCP

## Context
AI agents (Claude Desktop, Cursor) need to call platform tools.

## Decision
MCP (Model Context Protocol) server exposing tools.

## Consequences
+ Standard protocol
+ Works with any MCP client
+ Machine-readable tool schemas
- Spec evolving

## Alternatives
- Custom REST API: every agent needs custom integration
- LangChain tools: Python-only