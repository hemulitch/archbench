# Templates keep their meaning across rendering modes

Enabling async rendering changes how Jinja consumes values, including async
iterables. The same template and data produce the same result in synchronous
and asynchronous environments. Keep built-in filter options and results aligned
across their rendering implementations.

See Async Support in the upstream `docs/api.rst`.
