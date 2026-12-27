# Autoflush runs before ORM reads

## Status

Accepted

## Context

A read can depend on pending changes scheduled earlier in the Session.

## Decision

Keep autoflush at ORM execution boundaries and honor both the Session setting and no_autoflush. Transaction-boundary flushes are unconditional.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/session_basics.rst)
