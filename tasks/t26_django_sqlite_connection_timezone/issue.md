# Respect local storage time when querying SQLite dates

An application stores its SQLite timestamps in `Asia/Bangkok` and uses
`Africa/Nairobi` for reporting. With `USE_TZ` enabled, a timestamp stored just
after midnight can belong to the previous day in the report. At present,
`DateTimeField` date/time filters and the SQLite extract and truncate functions
can return the wrong day or hour. Correct those queries while preserving their
behavior for UTC storage and when time-zone support is turned off.
