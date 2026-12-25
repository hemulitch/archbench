# Discard samples older than the checkpoint boundary

## Status

Accepted

## Context

Checkpoint compaction discards historical sample records whose data is already outside Head.

## Decision

Apply the checkpoint minimum timestamp to sample records. Series records have a separate retention decision based on reference use.

## Project reference

[Source at the benchmark revision](../../tsdb/wlog/checkpoint.go)
