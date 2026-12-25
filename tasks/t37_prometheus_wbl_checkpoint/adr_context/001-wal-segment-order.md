# Replay references in WAL order

## Status

Accepted

## Context

Later sample records refer to IDs registered by series records.

## Decision

Restore the last available checkpoint and then replay later WAL segments in order. A checkpoint is a prefix replacement.

## Project reference

[Source at the benchmark revision](../../tsdb/head.go)
