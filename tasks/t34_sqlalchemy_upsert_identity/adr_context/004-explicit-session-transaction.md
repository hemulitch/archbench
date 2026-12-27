# Autobegin remains configurable

## Status

Accepted

## Context

Applications may manage transaction start explicitly.

## Decision

When autobegin is disabled, an operation requiring a transaction waits for the caller to call Session.begin by reporting the missing transaction. Do not silently start one.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/session_basics.rst)
