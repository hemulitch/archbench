# Test invocation owns process-state changes only within the call

`CliRunner` isolates a command by temporarily redirecting its streams and
applying a test environment. Changes to process-wide resources are scoped to
that invocation. Restore the original destinations and values when execution
leaves the invocation, including when a command exception is propagated.

This decision summarizes the preexisting lifecycle of `CliRunner.isolation()`
in `src/click/testing.py`.
