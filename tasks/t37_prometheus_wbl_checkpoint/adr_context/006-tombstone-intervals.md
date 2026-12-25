# Deletion remains time bounded

## Status

Accepted

## Context

A delete can cover only part of the lifetime of a series.

## Decision

Retain the tombstone interval semantics when replaying. Restoring a series reference does not restore samples covered by a live tombstone.

## Project reference

[Source at the benchmark revision](../../tsdb/head_wal.go)
