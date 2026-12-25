# Labels determine the logical series

## Status

Accepted

## Context

Duplicate physical series references can appear after replay.

## Decision

Merge references for the same label set into one Head series. Keep physical reference lookup available for replay that still carries the old numeric ID.

## Project reference

[Source at the benchmark revision](../../tsdb/head_wal.go)
