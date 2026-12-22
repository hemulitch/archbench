# Capture file-descriptor output in CliRunner

Some CLI commands write directly to the stdout and stderr file descriptors.
Those bytes are absent from the result when Click only replaces Python stream
objects. Add a `capture="fd"` option to `CliRunner` on POSIX. Include direct
writes to descriptor 1 in the result's stdout and direct writes to descriptor
2 in stderr.

Keep Python-level capture as the default. It should leave low-level output
alone and report that the redirected streams do not provide a file descriptor.
Validate the requested capture mode.
