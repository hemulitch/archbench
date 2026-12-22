# Add standalone deprecation middleware

Expose `middleware.Deprecation(deprecatedAt time.Time, links ...string)` for a
route that remains usable while clients migrate. Set the RFC 9745
`Deprecation` response header to an at-sign followed by the date's Unix
timestamp, in seconds. Preserve any existing `Link` values and add each
supplied value verbatim. With no supplied values, leave `Link` alone.

Allow past deprecation dates and reject a zero `time.Time` when configuring
the middleware. Continue serving the wrapped handler with its original
request, status and body. Preserve the existing behavior of `Sunset`.
