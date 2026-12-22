# Defer field serialization until logging

Constructing a structured field does not run its user-provided serializers. The active logger selects its encoder and only serializes fields when emitting an entry. In particular, disabled log levels must not invoke a nested object marshaler.
