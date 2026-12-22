# Decode Zstandard-compressed responses

HTTP servers can send responses with `Content-Encoding: zstd`. Add support for
Zstandard in HTTPX's response decoding pipeline. When the codec is available,
the client's default `Accept-Encoding` must advertise `zstd`.

Decode both in-memory responses and streamed responses split across transport
chunks. A response body can contain concatenated Zstandard frames. Report
invalid or incomplete compressed data through the usual HTTPX decoding error.
