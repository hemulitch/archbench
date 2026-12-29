from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import source  # noqa: E402


def test_source_cache_separates_submodule_selections(tmp_path, monkeypatch):
    cache = tmp_path / "sources"
    monkeypatch.setattr(source, "CACHE", cache)
    commit = "1" * 40
    legacy = cache / commit
    (legacy / "proto").mkdir(parents=True)
    (legacy / "proto" / "file").touch()
    (legacy / ".gitmodules").write_text('[submodule "proto"]\n\tpath = proto\n')
    real_run = source.subprocess.run

    def run(command, *, cwd=None, **kwargs):
        if command[1] == "config":
            return real_run(command, **kwargs)
        if "init" in command and "submodule" not in command:
            (Path(command[-1]) / ".git").mkdir(parents=True)
        if "fetch" in command:
            return source.subprocess.CompletedProcess(command, 0, "", "")
        if "submodule" in command:
            for path in command[command.index("--") + 1:]:
                module = cwd / path
                module.mkdir()
                (module / ".git").touch()
                (module / "file").touch()

    monkeypatch.setattr(source.subprocess, "run", run)
    monkeypatch.setattr(source.subprocess, "check_output", lambda *args, **kwargs: commit)

    def snapshot(*submodules):
        return source.task_source(tmp_path, {"source": {"url": "https://example.test/task.git",
                                                         "commit": commit, "submodules": list(submodules)}})

    empty = snapshot()
    proto = snapshot("proto")
    other = snapshot("other")
    both = snapshot("proto", "other")
    assert len({legacy, empty, proto, other, both}) == 5
    assert not (empty / "proto" / "file").exists()
    assert (proto / "proto" / "file").exists()
    assert not (proto / "other" / "file").exists()
    assert snapshot("other", "./proto", "proto") == both
