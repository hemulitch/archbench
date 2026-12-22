# Correct business-day arithmetic from weekend dates

When `addBusinessDays` starts on a Saturday or Sunday, adding or subtracting
a nonzero whole number of business weeks can return another weekend.
Count the requested number of weekdays in the given direction and return the
last counted weekday, preserving the local time of day.

For example, adding five business days to Sunday, August 18, 2019 should
return Friday, August 23. Subtracting five should return Monday, August 12.
