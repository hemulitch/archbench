# WBL segment removal follows OOO truncation

## Status

Accepted

## Context

Old late samples are moved from the Head path during compaction.

## Decision

Advance WBL truncation through the OOO compaction path. WAL and WBL segment numbers describe different logs.

## Project reference

[Source at the benchmark revision](../../tsdb/head.go)
