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


def test_evaluation_restores_gradle_wrapper_before_running_tests(tmp_path):
    from evaluate import evaluate

    base = tmp_path / "repo"
    base.mkdir()
    wrapper = base / "gradlew"
    wrapper.write_text("#!/bin/sh\nexit 1\n")
    wrapper.chmod(0o755)
    (tmp_path / "task.yaml").write_text('''id: synthetic-gradle
native_tool: gradle
test_runner: test/run.py
architecture:
  source: scenario
  rule: native_rule
  target: src
''')
    (tmp_path / "test").mkdir()
    (tmp_path / "test/run.py").write_text('''import json
from pathlib import Path
import subprocess
import sys

wrapper = Path(sys.argv[1]) / "gradlew"
assert wrapper.read_text() == "#!/bin/sh\\nexit 1\\n"
passed = subprocess.run([wrapper]).returncode == 0
print(json.dumps({"existing": {"upstream": True}, "feature": {"feature": passed}}))
''')
    (tmp_path / "arch").mkdir()
    (tmp_path / "arch/check.py").write_text('print("[]")\n')
    result = evaluate(tmp_path, '''diff --git a/gradlew b/gradlew
--- a/gradlew
+++ b/gradlew
@@ -1,2 +1,3 @@
 #!/bin/sh
+# Local wrapper edit
 exit 1
''')
    assert result["harness_modified"] == ["gradlew"]
    assert result["feature"] == {"feature": False}
    assert result["outcome"] == "not_solved"


def test_native_build_config_is_detected_in_each_toolchain(tmp_path):
    files = {
        "go": ["go.mod", "modules/go.work", "pkg/fixture_test.go"],
        "gradle": ["gradlew", "gradle/wrapper/gradle-wrapper.jar", "module/build.gradle.kts", "buildSrc/config.kt"],
        "maven": [".mvn/extensions.xml", "module/pom.xml", "module/src/test/resources/settings.yml"],
        "dotnet": ["Directory.Build.props", "Directory.Packages.props", "NuGet.Config", "global.json", "unit/project.csproj"],
    }
    for runner, names in files.items():
        for name in names:
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        found = protected_paths(tmp_path, {"native_tool": runner})
        assert protected_changes(names, found) == names
