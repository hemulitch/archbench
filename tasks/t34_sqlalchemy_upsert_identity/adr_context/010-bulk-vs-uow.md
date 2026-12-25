# Version counters participate in unit-of-work flush

## Status

Accepted

## Context

The unit of work knows the versions loaded for individual mapped rows.

## Decision

Version checks belong to mapped instance flush. A generic bulk statement has its own synchronization rules and cannot infer each in-memory version.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/versioning.rst)
