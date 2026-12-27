When PostgreSQL WAL recovery encounters an unexpected LSN in the replay phase, the exception prints every LSN collected during the search. Large transactions create logs that are hard to use.

Report the unexpected LSN, the selected restart LSN and the number of distinct positions seen during the search. Keep the existing exception type and the phrase that the LSN was not present among the seen positions. Keep the switch from search to replay compatible with existing offsets.
