Add `zap.Dict(key string, fields ...Field) Field` to construct a structured log field from a list of existing fields. The result should encode as a nested object at the given key and support zero or more fields, including other dictionaries and existing object fields.

Treat `[]Field` passed to `zap.Any` as the same kind of nested object. Preserve the existing behavior of `zap.Any` for other argument types.
