# Dialect builders own upsert syntax

## Status

Accepted

## Context

SQLite and PostgreSQL have similar conflict clauses with dialect-specific behavior.

## Decision

Build conflict clauses through the dialect insert API. Generic ORM execution consumes the compiled DML without rewriting dialect conflict targets.

## Project reference

[Source at the benchmark revision](../../lib/sqlalchemy/dialects/sqlite/dml.py)
