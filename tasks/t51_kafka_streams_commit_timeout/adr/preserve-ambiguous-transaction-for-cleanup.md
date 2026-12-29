# Keep ambiguous transactions open for cleanup
Status: Accepted

A timeout from commit is ambiguous. A Streams task may retry the same transaction or close dirty, which attempts to abort the outstanding producer transaction. Do not clear the in-flight marker until commit succeeds or cleanup resolves the transaction. Offsets and output records belong to the same transaction.
