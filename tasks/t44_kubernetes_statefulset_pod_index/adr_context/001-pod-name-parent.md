# Pod names encode StatefulSet membership

## Status

Accepted

## Context

Reconciliation handles Pods listed by a selector and may encounter unrelated objects.

## Decision

Parse the parent name and ordinal from the Pod name. A matching selector alone cannot establish StatefulSet membership.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
