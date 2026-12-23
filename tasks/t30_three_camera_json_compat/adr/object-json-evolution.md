# New ObjectLoader fields are optional when reading JSON

A scene saved by an earlier release may have no value for an object property
added to the JSON representation later. The loader applies a serialized field
when present and otherwise keeps the constructed object's defaults. This is
how existing optional fields such as `layers`, `castShadow` and `visible`
are read by `ObjectLoader.parseObject`.

Source: [ObjectLoader on the baseline revision](https://github.com/mrdoob/three.js/blob/114134e195a451fdbaa8d2e9492d869d5c853814/src/loaders/ObjectLoader.js#L940-L990).
