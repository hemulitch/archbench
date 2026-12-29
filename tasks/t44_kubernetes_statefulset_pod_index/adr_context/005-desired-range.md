# A desired replica range starts at spec.ordinals.start

## Status

Accepted

## Context

Different applications can use nonzero ordinal ranges.

## Decision

Use spec.ordinals.start as the inclusive lower bound and the sum of start and replicas as the exclusive upper bound.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
