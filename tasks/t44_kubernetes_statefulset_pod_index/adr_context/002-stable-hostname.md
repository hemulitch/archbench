# Pod network identity is set at creation

## Status

Accepted

## Context

The StatefulSet binds a Pod to the service name and stable DNS identity.

## Decision

Initialize hostname and subdomain at Pod creation so DNS uses the StatefulSet’s governing Service.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
