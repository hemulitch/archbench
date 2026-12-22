package afero

import (
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

func TestArchBenchBackendIsolation(t *testing.T) {
	root := t.TempDir()
	if err := os.WriteFile(filepath.Join(root, "host-only"), nil, 0o600); err != nil {
		t.Fatal(err)
	}

	memory := NewMemMapFs()
	if err := memory.MkdirAll(root, 0o700); err != nil {
		t.Fatal(err)
	}
	if err := WriteFile(memory, filepath.Join(root, "memory-only"), nil, 0o600); err != nil {
		t.Fatal(err)
	}

	var paths []string
	record := func(path string, _ fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		relative, err := filepath.Rel(root, path)
		if err == nil {
			paths = append(paths, relative)
		}
		return err
	}
	err := Walk(memory, root, func(path string, _ os.FileInfo, err error) error {
		return record(path, nil, err)
	})
	expected := []string{".", "memory-only"}
	if err != nil || !reflect.DeepEqual(paths, expected) {
		t.Errorf("backend isolation: Walk visited %v, expected %v (error: %v)", paths, expected, err)
	}

	// BEGIN WALKDIR
	paths = nil
	if err := WalkDir(memory, root, record); err != nil || !reflect.DeepEqual(paths, expected) {
		t.Errorf("backend isolation: WalkDir visited %v, expected %v (error: %v)", paths, expected, err)
	}
	paths = nil
	wrapped := Afero{Fs: memory}
	if err := wrapped.WalkDir(root, record); err != nil || !reflect.DeepEqual(paths, expected) {
		t.Errorf("backend isolation: Afero.WalkDir visited %v, expected %v (error: %v)", paths, expected, err)
	}
	// END WALKDIR
}
