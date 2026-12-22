# Keep third-party response decoders optional

Applications can install and use the core HTTP client without installing
third-party response codecs. Distribute these codecs through package extras.
Only advertise the encodings that the current installation can decode.

This decision summarizes the upstream dependency model at the pinned revision.
See the Dependencies section of `docs/index.md` and the Brotli integration in
`pyproject.toml`, `httpx/_compat.py` and `httpx/_decoders.py`.
