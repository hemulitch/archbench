# RETURNING reuses ORM result adaptation

## Status

Accepted

## Context

INSERT RETURNING and SELECT both expose ORM entities and scalar expressions.

## Decision

Use the ORM result-loading path for mapped entities and honor the expressions in the original RETURNING projection.

## Project reference

[Source at the benchmark revision](../../lib/sqlalchemy/orm/bulk_persistence.py)
