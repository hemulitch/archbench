# Slice a SequenceView backed by an index-only sequence

The read-only `SequenceView` supports wrapping a `collections.deque`. Indexing
works, but taking a slice raises an error because a deque accepts only integer
indexes. Make slices work on these sequences and return the selected elements
as a list. Follow Python slice semantics for bounds, steps, and reversed
slices. Preserve the result type for targets that handle slices themselves.
