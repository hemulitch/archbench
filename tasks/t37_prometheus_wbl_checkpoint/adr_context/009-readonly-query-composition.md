# The query path combines in-order and late data

## Status

Accepted

## Context

A query over Head can overlap newly written out-of-order samples.

## Decision

Expose one logical query result through the Head and OOO query composition without requiring callers to query either log directly.

## Project reference

[Source at the benchmark revision](../../tsdb/db.go)
