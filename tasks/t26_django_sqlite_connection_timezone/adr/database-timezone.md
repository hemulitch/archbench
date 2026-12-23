# SQLite interprets stored datetimes in the active connection's time zone

A SQLite datetime is stored without a time-zone offset. Its source zone comes
from the `TIME_ZONE` of the database connection that reads it. Django then
converts it into the requested query time zone. Multiple database aliases can
use different storage zones, including UTC. The application-wide setting and
the default alias cannot supply the source zone for another connection.

Source: [Django 2.0 database TIME_ZONE setting](https://docs.djangoproject.com/en/2.0/ref/settings/#std-setting-DATABASE-TIME_ZONE).
