# Retain the WAL search membership until the selected cursor is seen
Status: Accepted

After a PostgreSQL restart the connector locates a restart LSN in one pass and filters messages in a second pass. Keep every distinct position observed during location available to the replay filter until it reaches the selected restart point. Only an actually absent valid LSN is an inconsistency. PostgreSQL may put many rows in one transaction, and the number of distinct LSNs does not change this contract.
