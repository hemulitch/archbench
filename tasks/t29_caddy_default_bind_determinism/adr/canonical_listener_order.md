# Canonicalize listener addresses in adapted Caddyfiles

The Caddyfile adapter orders server associations by their first listener so
that the server names in generated JSON are stable. Address collections
assembled with Go maps must be sorted before they determine server names or
are emitted as listener arrays. Swapping the order of equivalent default bind
addresses must leave the adapted JSON unchanged.
