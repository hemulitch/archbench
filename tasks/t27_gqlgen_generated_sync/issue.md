# Use any for generated argument map initializers

Modernize the generated Go argument parsers to initialize their local argument maps using Go's `map[string]any` spelling. The argument values and their parsing behavior should stay the same. Update the checked-in generated fixtures, including the Todo example.
