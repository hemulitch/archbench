# Nested savepoints have a separate transaction handle

## Status

Accepted

## Context

A nested rollback should leave the outer transaction open.

## Decision

Complete the savepoint using the transaction object returned by begin_nested. Session.commit addresses the outer transaction.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/session_transaction.rst)
