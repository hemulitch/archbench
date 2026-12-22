# Display ISO timestamps in the failed catalog entities table

The Last Discovery and Next Refresh columns can show an invalid date for real
catalog timestamps. Accept ISO 8601 strings containing a UTC designator or an
explicit offset and JavaScript `Date` objects. Show the instant in the user's
local time zone, with date, time to seconds, and a time zone label. Keep the
current invalid-date behavior for malformed and empty values.
