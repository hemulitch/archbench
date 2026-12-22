# Route filesystem operations through the selected backend

An Afero operation must use the `Fs` passed by the caller or held by the receiver. An application can switch from a host-backed filesystem to an in-memory or custom backend without changing its calls. Walking a path should therefore obtain its root metadata and directory entries from that backend.
