# The ORM preserves object identity within a Session

## Context

Different SQL statements can return the same row. The caller may already hold a reference to the loaded object.

## Decision

For the same identity within a Session, the ORM reuses the loaded Python object. With `populate_existing`, result loading refreshes the attributes on that object.
