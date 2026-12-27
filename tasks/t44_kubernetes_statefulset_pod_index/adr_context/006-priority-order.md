# Ordered reconciliation observes predecessor readiness

## Status

Accepted

## Context

Dependent replicas may assume lower desired ordinals are ready before they start.

## Decision

Honor OrderedReady when creating Pods and terminating excess replicas. Parallel pod management relaxes sequencing.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_control.go)
