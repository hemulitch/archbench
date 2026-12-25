# A desired replica range starts at spec.ordinals.start

## Status

Accepted

## Context

Different applications can use nonzero ordinal ranges.

## Decision

Compute the desired ordinal interval from spec.ordinals.start and replicas. An index in the controller's local replica slice represents a position within that interval.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
