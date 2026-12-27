# Flush derives updates from object state

## Status

Accepted

## Context

Change tracking supports multiple attribute assignments before a flush.

## Decision

Use the unit-of-work instrumentation to compute pending changes and batch updates by the columns that actually changed.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/session_basics.rst)
