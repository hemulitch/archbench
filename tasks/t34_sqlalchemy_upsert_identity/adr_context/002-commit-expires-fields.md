# Commit expires loaded attributes

## Status

Accepted

## Context

A new transaction can see state written by other transactions.

## Decision

By default expire loaded fields when a transaction commits. The Session option expire_on_commit=False keeps those fields loaded.

## Project reference

[Source at the benchmark revision](../../doc/build/orm/session_basics.rst)
