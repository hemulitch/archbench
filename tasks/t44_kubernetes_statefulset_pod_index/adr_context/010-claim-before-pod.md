# Provision required claims before creating Pods

## Status

Accepted

## Context

A Pod references named PersistentVolumeClaims from the StatefulSet templates.

## Decision

Create missing claims before requesting Pod creation. Treat an already existing claim as reusable when reconciling a replacement.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_pod_control.go)
