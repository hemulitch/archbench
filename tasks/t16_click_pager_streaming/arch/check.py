import io
import json
import os
import shutil
import sys
from pathlib import Path
from unittest.mock import patch


def check(workspace):
    sys.path.insert(0, str(workspace / "src"))
    import click
    import click._termui_impl as termui

    raw = io.BytesIO()
    stdout = io.TextIOWrapper(raw, encoding="utf-8", newline="\n")
    observed = []

    def fragments():
        yield "first "
        observed.append(raw.getvalue())
        yield "second"
        observed.append(raw.getvalue())

    with (
        patch.object(termui, "isatty", return_value=True),
        patch.object(termui, "_default_text_stdout", return_value=stdout),
        patch.object(shutil, "which", return_value=None),
        patch.dict(os.environ, {"PAGER": "archbench-missing-pager"}),
    ):
        click.echo_via_pager(fragments())

    if observed != [b"first ", b"first second"]:
        return ["pager output is not visible at the destination before the next fragment is requested"]
    return []


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
