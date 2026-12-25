# Flush derives updates from object state

## Status

Accepted

## Context

Change tracking supports multiple attribute assignments before a flush.

## Decision

Use the unit-of-work instrumentation to compute pending changes. An execution option for result loading must keep the caller's flush policy.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/session_basics.rst)
