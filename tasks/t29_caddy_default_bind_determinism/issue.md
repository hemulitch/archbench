# Accept multiple addresses in Caddyfile default_bind

Let a single global `default_bind` option specify multiple addresses, including
an IPv4 and IPv6 pair. Use these addresses as the listener defaults for each
site, keeping that site's port. A site with an explicit `bind` must continue
to use only the addresses from that directive, and a single-address
`default_bind` must keep its existing behavior.
