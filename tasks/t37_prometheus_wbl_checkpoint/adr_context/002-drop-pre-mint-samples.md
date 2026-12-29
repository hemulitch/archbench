# Discard samples older than the checkpoint boundary

## Status

Accepted

## Context

Checkpoint compaction discards historical sample records whose data is already outside Head.

## Decision

Apply the checkpoint minimum timestamp to sample records, including histogram records, when compacting the log.

## Project reference

[Source at the benchmark revision](../../tsdb/wlog/checkpoint.go)
