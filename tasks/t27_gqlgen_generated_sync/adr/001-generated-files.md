# Keep generated source in sync with its inputs

The repository checks the generated Go files into version control. When generator code, templates, schemas or configuration change, regenerate the affected output before committing it. Running the normal generator against the repository should leave the checked-in generated files unchanged.

Source: [the original generation check](https://github.com/99designs/gqlgen/blob/fbe0246f8c04793501996a76591ee3a43c5a9b43/.github/workflows/check-generate).
