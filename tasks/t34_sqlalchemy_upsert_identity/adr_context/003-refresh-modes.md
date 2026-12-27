# Expiration and refresh share loading paths

## Status

Accepted

## Context

Stale attributes may be reloaded immediately or on the next access.

## Decision

Keep expire as a deferred reload and refresh as an immediate database read. Relationship loading follows the loader options for that operation.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/session_state_management.rst)
