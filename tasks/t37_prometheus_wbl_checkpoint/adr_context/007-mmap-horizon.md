# Head chunk replay respects the mmap horizon

## Status

Accepted

## Context

Some Head chunks already live on disk when the process restarts.

## Decision

Account for mapped chunks during replay so records recreate only the samples still needed by Head.

## Project reference

[Source at the benchmark revision](../../tsdb/head_wal.go)
