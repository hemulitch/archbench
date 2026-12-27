# ORM execution options can be set on the statement or call

## Status

Accepted

## Context

Bulk DML can enter through a statement builder or through Session.execute.

## Decision

Read ORM execution options at the ORM execution boundary. An explicit setting on a call takes precedence over the same statement setting.

## Project reference

[Source at the benchmark revision](../../lib/sqlalchemy/orm/context.py)
