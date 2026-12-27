# A checkpoint keeps the latest metadata

## Status

Accepted

## Context

Metadata such as the type, unit and help text can be written several times across WAL segments.

## Decision

Compact successive metadata updates to the latest entry for each series reference.

## Project reference

[Source at the benchmark revision](../../tsdb/wlog/checkpoint.go)
