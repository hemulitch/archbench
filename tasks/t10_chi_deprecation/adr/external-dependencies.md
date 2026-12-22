# Build the router with the Go standard library

The chi router and its bundled middleware must build without external
dependencies. New middleware can use chi's own packages and the Go standard
library.

This decision summarizes the Features section of the upstream README and the
dependency-free Go module at the original revision.
