# Claim ownership follows the retention policy

## Status

Accepted

## Context

Scaling down and deleting a StatefulSet have separate retention settings.

## Decision

Set PVC owner references according to the policy for the corresponding scale-down or deletion event.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
