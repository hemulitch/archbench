# Keep borrowed stdout open when a pager is unavailable

When Click detects a TTY, a configured pager may be unavailable because the
executable is missing. In this case Click falls back to writing to stdout.
If stdout is a caller-owned text stream with a binary buffer, the paging
wrapper can close the buffer when it is destroyed.

Fix the fallback for both `get_pager_file` and `echo_via_pager`. The output
must still appear on the existing stream, and callers must be able to write to
that stream after the pager finishes.
