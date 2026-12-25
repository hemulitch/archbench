# Availability observes minReadySeconds

## Status

Accepted

## Context

A Ready Pod may have reached that status too recently to count as available.

## Decision

Distinguish Ready from Available in status and update decisions. Apply the configured readiness interval to availability.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
