# Reuse physical type IDs for Astropy units

Calculating a unit's physical type ID currently repeats the unit decomposition
on each lookup. Reuse the result on repeated lookups of the same unit while
preserving the IDs returned for units of different scales and physical types.
