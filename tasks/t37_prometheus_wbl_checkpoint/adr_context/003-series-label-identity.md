# Labels determine the logical series

## Status

Accepted

## Context

Append requests can describe the same series with separate label objects.

## Decision

Index Head series by label set. Use the label hash to find candidates and compare labels to resolve collisions.

## Project reference

[Source at the benchmark revision](../../tsdb/head_wal.go)
