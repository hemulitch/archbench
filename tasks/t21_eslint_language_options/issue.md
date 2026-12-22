# Normalize language options when finalizing flat config

When ESLint finalizes flat config, a language can supply an optional
`normalizeLanguageOptions` hook. Call this hook after validating the merged
options and expose its result as the finalized options used by the linter.
Languages without the hook should keep their validated options.

For JavaScript, expose edition numbers as ECMAScript years. With the default
parser, propagate the configured source type to the parser options and
disable global return for modules. The legacy eslintrc behavior should remain
compatible.
