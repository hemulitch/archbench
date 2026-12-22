# Make groupby case-insensitive by default

The `groupby` filter should group strings case-insensitively by default, like
the other comparison filters. The displayed group key should retain the
spelling of the first matching item. Add a `case_sensitive=True` option for
templates where differently capitalized strings represent distinct groups.
Continue to support dot-separated attribute names and a default for missing
attributes.
