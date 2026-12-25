# Rolling partition controls eligibility for template changes

## Status

Accepted

## Context

A rolling update can intentionally leave a subset of replicas on an older revision.

## Decision

Use the rolling update partition when choosing the desired template revision. Reconcile identity and storage separately from revision selection.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_control.go)
