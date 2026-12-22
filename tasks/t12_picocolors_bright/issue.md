# Add bright ANSI colors

Expose bright formatters for the eight foreground colors from black to white
and their eight background counterparts. Use the existing formatter conventions,
including proper nesting and plain string conversion when color is disabled.

Expose the new names on the default export, on objects from `createColors()`,
and in the published TypeScript declarations. The browser build should expose
the same names with its usual plain-text behavior.
