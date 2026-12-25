# Revision status tracks current and updated replicas

## Status

Accepted

## Context

A rollout can contain two live template revisions at once.

## Decision

Maintain separate counts and revision identities while reconciling. Do not promote the current revision until the update completes.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_control.go)
