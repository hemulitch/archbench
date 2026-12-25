# Normal WAL expiry bounds metadata retention

## Status

Accepted

## Context

Live memory can outlast the WAL segments in which a series was first defined, and old references must eventually disappear.

## Decision

Use the live reference and expiry bookkeeping during checkpoint creation. Keep an exception scoped to the records and log whose replay still needs it.

## Project reference

[Source at the benchmark revision](../../tsdb/head.go)
