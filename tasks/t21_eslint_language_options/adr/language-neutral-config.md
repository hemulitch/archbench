# Keep language-specific behavior in language plugins

ESLint core manages plugin selection, configuration and the linting lifecycle.
Each language object owns the semantics of its language, including how to
interpret language options and prepare its parser. Common configuration
invokes the language interface without knowing the parser or option names.

See the upstream extension guide in `docs/src/extend/languages.md`.
