# Install a checkpoint before deleting its input

## Status

Accepted

## Context

Truncating the old segments depends on a readable replacement.

## Decision

Write and close the new checkpoint before publishing it. Preserve the old recovery input if checkpoint creation fails.

## Project reference

[Source at the benchmark revision](../../tsdb/wlog/checkpoint.go)
