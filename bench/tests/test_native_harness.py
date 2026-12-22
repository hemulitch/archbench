import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluate import protected_changes  # noqa: E402
from run_agent import tree_hash  # noqa: E402
from validate import protected_paths, restore_tests  # noqa: E402


def test_native_tests_are_restored_and_added_tests_are_removed(tmp_path):
    task = {"protected_test_paths": ["**/*_test.go"]}
    base = tmp_path / "base"
    base.mkdir()
    (base / "root_test.go").write_text("upstream root test", encoding="utf-8")
    (base / "middleware").mkdir()
    (base / "middleware" / "handler_test.go").write_text("upstream handler test", encoding="utf-8")

    workspace = tmp_path / "candidate"
    shutil.copytree(base, workspace)
    (workspace / "root_test.go").write_text("changed test", encoding="utf-8")
    (workspace / "middleware" / "handler_test.go").unlink()
    (workspace / "middleware" / "added_test.go").write_text("added test", encoding="utf-8")
    (workspace / "middleware" / "handler.go").write_text("candidate code", encoding="utf-8")

    original = protected_paths(base, task)
    combined = original | protected_paths(workspace, task)
    touched = ["root_test.go", "middleware/handler_test.go", "middleware/added_test.go", "middleware/handler.go"]
    assert protected_changes(touched, original) == ["root_test.go", "middleware/handler_test.go"]
    assert protected_changes(touched, combined - original) == ["middleware/added_test.go"]

    restore_tests(workspace, base, combined)
    assert (workspace / "root_test.go").read_text(encoding="utf-8") == "upstream root test"
    assert (workspace / "middleware" / "handler_test.go").read_text(encoding="utf-8") == "upstream handler test"
    assert (workspace / "middleware" / "handler.go").read_text(encoding="utf-8") == "candidate code"
    assert not (workspace / "middleware" / "added_test.go").exists()


def test_task_hash_uses_dependency_lock_but_ignores_installed_modules(tmp_path):
    test_dir = tmp_path / "test"
    test_dir.mkdir()
    lock = test_dir / "package-lock.json"
    lock.write_text("pinned version", encoding="utf-8")
    original = tree_hash(tmp_path)

    modules = test_dir / "node_modules"
    modules.mkdir()
    (modules / "runtime.js").write_text("installed dependency", encoding="utf-8")
    assert tree_hash(tmp_path) == original

    lock.write_text("updated version", encoding="utf-8")
    assert tree_hash(tmp_path) != original
