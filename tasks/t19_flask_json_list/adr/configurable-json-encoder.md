# Use the configured encoder for JSON responses

Applications can customize JSON encoding with `Flask.json_encoder`, and a
blueprint can select its own encoder with `Blueprint.json_encoder`. Use this
selection for JSON responses derived from a view's return value. The
blueprint's encoder takes precedence on its own routes.
