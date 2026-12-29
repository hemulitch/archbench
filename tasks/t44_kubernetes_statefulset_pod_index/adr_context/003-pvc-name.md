# Volume claim templates take precedence over matching volumes

## Status

Accepted

## Context

The Pod template can declare volumes that share a name with a volume claim template.

## Decision

Generate the volume from the claim template when its name collides with a Pod template volume. Keep the remaining volumes.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
