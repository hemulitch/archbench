# StatefulSet identity uses absolute ordinals

## Context

A StatefulSet can start its replica range at a nonzero ordinal. The Pod name, index label and selected PVC describe the same replica.

## Decision

Set the Pod index label to the absolute ordinal that appears in the Pod and PVC names. Replacing the Pod preserves that index when the replica range starts above zero.
