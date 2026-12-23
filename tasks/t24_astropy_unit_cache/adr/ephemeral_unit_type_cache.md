# Keep derived unit metadata out of serialized state

Astropy units are pickled for uses such as sending data between processes.
`UnitBase.__getstate__` already excludes its memoized hash because it belongs to
the current process. The cached physical type ID is also derived metadata.
A round trip should restore the unit definition and let the receiving process
compute that ID when it needs it.
