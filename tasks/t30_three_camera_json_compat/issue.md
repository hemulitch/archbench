# Preserve the camera up vector in scene JSON

A `PerspectiveCamera` with a custom `up` vector loses that vector after
serializing the scene to JSON and loading it again with `ObjectLoader`.
Include the vector in the object's JSON representation and restore it
when reading the document. The camera must keep the same orientation behavior
for subsequent `lookAt` calls after the round trip.
