import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate


def test_progress_shows_variant_and_count(capsys):
    progress = validate.ValidationProgress(2)
    progress.case(1, "t1_example")
    progress.variant("base", "start")
    progress.variant("base", "OK")
    log = capsys.readouterr().err
    assert "case 1/2 t1_example: preparing" in log
    assert "t1_example/base: running" in log
    assert "1/6 variants" in log
    assert "t1_example/base: OK" in log


def test_partial_report_keeps_finished_cases_if_interrupted(tmp_path, monkeypatch):
    for name in ("t1_example", "t2_example"):
        path = tmp_path / "tasks" / name
        path.mkdir(parents=True)
        (path / "task.yaml").touch()
    output = tmp_path / "validation.json"
    monkeypatch.setattr(validate, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["validate.py", "--output", str(output)])

    def run(task_dir, progress):
        if task_dir.name == "t2_example":
            raise KeyboardInterrupt
        return {"id": task_dir.name, "variants": {}}

    monkeypatch.setattr(validate, "validate", run)
    with pytest.raises(KeyboardInterrupt):
        validate.main()
    assert not output.exists()
    assert json.loads((tmp_path / "validation.partial.json").read_text()) == [
        {"id": "t1_example", "variants": {}}
    ]
