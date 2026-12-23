# Render object clones share geometry and material resources

A scene object clone owns its list of material slots. The `Material` instances
and geometry remain shared resources. Changes to a shared material's settings
are therefore visible in each object using it. To change one object's slots,
replace entries in its list. To make a new material resource, clone that
material explicitly.

The baseline's `Mesh.copy`, `Line.copy` and `Points.copy` already assign the
geometry and material references of the source object. This invariant applies
to the material instances inside the array when the slot list is copied.
