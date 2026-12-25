# Keep shard-local sort cursors tied to a point-in-time search
Status: Accepted

A search_after continuation reuses the saved sort tuple. The _shard_doc value is stable only inside a point-in-time (PIT) snapshot, so require a PIT whenever the tuple is sorted by _shard_doc. The same validation applies to the first page and to any continuation. Other sorts that have a globally meaningful ordering may be used independently of this constraint.
