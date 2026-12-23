# Isolate material slots when cloning a render object

A mesh, line, or point cloud can use an array of materials. After cloning one
of these objects, replacing a material in a slot of the clone can also replace
the material in the original. Make edits to either object's material list
independent, including slot replacement and changes to the list length, while
retaining the original material settings and order when the clone is created.
