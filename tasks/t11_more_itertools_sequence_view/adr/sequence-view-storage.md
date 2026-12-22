# Keep the storage cost of a sequence view proportional to its result

`SequenceView` is a read-only wrapper intended to avoid copying the sequence.
When an operation materializes selected elements, allocate storage for the
result. In particular, a small forward slice must avoid building a temporary
copy of the entire wrapped sequence.

This decision summarizes the role described in the existing `SequenceView`
docstring in `more_itertools/more.py`.
