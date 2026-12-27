# The out-of-order window applies to admission

## Status

Accepted

## Context

An append can arrive after newer samples for the same series.

## Decision

Use the configured out-of-order window to accept or reject the append. Persist accepted late samples through the out-of-order path.

## Project reference

[Source at the benchmark revision](../../tsdb/head_append.go)
