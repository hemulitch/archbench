from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare


def test_prepare_gqlgen_uses_copy_and_pinned_toolchain(tmp_path, monkeypatch):
    base = tmp_path / "source"
    (base / "_examples").mkdir(parents=True)
    calls = []
    monkeypatch.setattr(prepare, "task_source", lambda *_: base)
    monkeypatch.setattr(prepare, "run", lambda command, cwd, **env: calls.append((command, cwd, env)))
    prepare.prepare_task(tmp_path, {"id": "t27_gqlgen_generated_sync"})
    assert [c[0] for c in calls] == [["go", "mod", "download"], ["go", "mod", "download"],
                                    ["go", "generate", "./todo"]]
    assert all(c[1] != base and c[2]["GOTOOLCHAIN"] == "go1.23.6" for c in calls)
    assert all(c[2]["GOWORK"] == "off" for c in calls)


def test_prepare_native_source_only(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(prepare, "task_source", lambda *args: calls.append(args) or tmp_path)
    monkeypatch.setattr(prepare, "run", lambda *args, **kwargs: calls.append(args))
    prepare.prepare_task(tmp_path, {"id": "t36_avro_fast_reader_schema_evolution"})
    assert len(calls) == 1


def test_task_hash_excludes_machine_generated_dependencies(tmp_path):
    from run_agent import tree_hash

    (tmp_path / "task.yaml").write_text("id: sample")
    before = tree_hash(tmp_path)
    for name in (".venv", "test/deps", "test/target", "test/.gocache", "test/node_modules"):
        folder = tmp_path / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "artifact").write_text("machine-dependent")
    assert tree_hash(tmp_path) == before
    (tmp_path / "task.yaml").write_text("id: changed")
    assert tree_hash(tmp_path) != before


def test_prepare_retries_transient_source_failure(tmp_path, monkeypatch):
    calls = []

    def fetch(*args):
        calls.append(args)
        if len(calls) == 1:
            raise RuntimeError("network failure")
        return tmp_path

    monkeypatch.setattr(prepare, "task_source", fetch)
    monkeypatch.setattr(prepare.time, "sleep", lambda _: None)
    assert prepare.fetch_source(tmp_path, {}) == tmp_path
    assert len(calls) == 2
