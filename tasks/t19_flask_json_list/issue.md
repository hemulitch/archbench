# Accept list return values from view functions

A route can already return a dictionary to produce a JSON response. A route
should also be able to return a list directly. Preserve the list as a top-level
JSON array, including for an empty list. List-valued views should support the
same status and header tuple forms as dictionary-valued views.
