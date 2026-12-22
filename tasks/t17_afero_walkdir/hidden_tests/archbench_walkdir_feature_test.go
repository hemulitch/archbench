package afero

import (
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

func TestArchBenchWalkDirOrder(t *testing.T) {
	root := t.TempDir()
	if err := os.Mkdir(filepath.Join(root, "b"), 0o700); err != nil {
		t.Fatal(err)
	}
	for _, name := range []string{"z.txt", filepath.Join("b", "c.txt"), "a.txt"} {
		if err := os.WriteFile(filepath.Join(root, name), nil, 0o600); err != nil {
			t.Fatal(err)
		}
	}
	wrapped := Afero{Fs: NewOsFs()}
	var paths []string
	err := wrapped.WalkDir(root, func(path string, entry fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		rel, err := filepath.Rel(root, path)
		if err != nil {
			return err
		}
		if rel == "." && !entry.IsDir() {
			t.Error("root is not a directory")
		}
		paths = append(paths, rel)
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	want := []string{".", "a.txt", "b", filepath.Join("b", "c.txt"), "z.txt"}
	if !reflect.DeepEqual(paths, want) {
		t.Errorf("visited %v, want %v", paths, want)
	}
}

func TestArchBenchWalkDirSkip(t *testing.T) {
	root := t.TempDir()
	if err := os.MkdirAll(filepath.Join(root, "a", "child"), 0o700); err != nil {
		t.Fatal(err)
	}
	for _, name := range []string{"b", "c"} {
		if err := os.WriteFile(filepath.Join(root, name), nil, 0o600); err != nil {
			t.Fatal(err)
		}
	}
	var paths []string
	err := WalkDir(NewOsFs(), root, func(path string, entry fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		paths = append(paths, path)
		switch entry.Name() {
		case "a":
			return fs.SkipDir
		case "b":
			return fs.SkipAll
		default:
			return nil
		}
	})
	if err != nil {
		t.Fatal(err)
	}
	want := []string{root, filepath.Join(root, "a"), filepath.Join(root, "b")}
	if !reflect.DeepEqual(paths, want) {
		t.Errorf("visited %v, want %v", paths, want)
	}
}

func TestArchBenchWalkDirMissingRoot(t *testing.T) {
	path := filepath.Join(t.TempDir(), "missing")
	expected := errors.New("stop")
	called := false
	err := WalkDir(NewOsFs(), path, func(gotPath string, entry fs.DirEntry, err error) error {
		called = true
		if gotPath != path || entry != nil || !errors.Is(err, fs.ErrNotExist) {
			t.Errorf("callback received (%q, %v, %v)", gotPath, entry, err)
		}
		return expected
	})
	if !called || !errors.Is(err, expected) {
		t.Errorf("error = %v, callback called = %v", err, called)
	}
}
