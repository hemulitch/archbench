# Persistent claim names are derived from replica identity

## Status

Accepted

## Context

Replacing one Pod must reattach the storage of the same replica.

## Decision

Derive the claim name from the claim template, StatefulSet name and replica ordinal. Reuse an existing named claim.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
