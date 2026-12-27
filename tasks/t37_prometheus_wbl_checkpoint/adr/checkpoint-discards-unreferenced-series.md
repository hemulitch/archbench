# Checkpoints preserve references needed by both logs

## Context

On startup, TSDB restores series definitions from the WAL and its checkpoint before replaying late samples from the WBL.

## Decision

Keep the original series definition in the checkpoint while a retained WBL segment still references its ID. Expired definitions without live references are removed.
