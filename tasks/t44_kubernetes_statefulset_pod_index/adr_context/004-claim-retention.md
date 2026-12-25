# Claim ownership follows the retention policy

## Status

Accepted

## Context

Scaling down and deleting a StatefulSet have separate retention settings.

## Decision

Use the configured policy for PVC owner references. Membership and label repairs alone are not authorization to delete a claim.

## Project reference

[Source at the benchmark revision](../../pkg/controller/statefulset/stateful_set_utils.go)
