Add package-level `WalkDir(fs Fs, root string, fn fs.WalkDirFunc) error` and the corresponding `Afero.WalkDir(root string, fn fs.WalkDirFunc) error` method. The callback receives the root and each visited entry using the standard library's `fs.DirEntry` interface.

Visit entries in lexical order, honor `fs.SkipDir` and `fs.SkipAll`, send traversal errors to the callback, and do not follow symbolic links. Keep the existing `Walk` API and behavior.
