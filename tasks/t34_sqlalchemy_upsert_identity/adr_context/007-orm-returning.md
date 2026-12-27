# RETURNING preserves the requested projection

## Status

Accepted

## Context

An INSERT RETURNING projection may include scalar expressions and mapped columns.

## Decision

Expose the requested projection in order, and keep scalar expressions available alongside mapped columns.

## Project reference

[Source at the benchmark revision](../../lib/sqlalchemy/orm/bulk_persistence.py)
