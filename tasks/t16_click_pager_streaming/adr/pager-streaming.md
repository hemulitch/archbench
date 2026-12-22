# Deliver pager output as the iterable produces it

The pager consumes input lazily. After each write it flushes the chunk to
the active output destination, including stdout when no pager can be
launched. Slow producers must be able to display partial output before
they finish.

This decision summarizes the existing echo_via_pager compatibility contract
in CHANGES.rst and the terminal tests.
