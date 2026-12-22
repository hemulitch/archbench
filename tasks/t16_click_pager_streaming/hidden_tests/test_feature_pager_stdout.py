import gc
import io
import shutil

import click
import click._termui_impl as termui
import pytest


@pytest.mark.parametrize("use_tempfile", [False, True])
def test_borrowed_stream_survives_missing_pager(monkeypatch, use_tempfile):
    raw = io.BytesIO()
    stdout = io.TextIOWrapper(raw, encoding="utf-8", newline="\n")
    monkeypatch.setattr(termui, "WIN", use_tempfile)
    monkeypatch.setattr(termui, "isatty", lambda _: True)
    monkeypatch.setattr(termui, "_default_text_stdout", lambda: stdout)
    monkeypatch.setattr(shutil, "which", lambda _: None)
    monkeypatch.setenv("PAGER", "archbench-missing-pager")

    with click.get_pager_file() as pager:
        pager.write("first\n")
    del pager
    gc.collect()
    stdout.write("still open\n")
    stdout.flush()

    assert raw.getvalue().splitlines() == [b"first", b"still open"]


def test_echo_preserves_stdout_and_final_output(monkeypatch):
    raw = io.BytesIO()
    stdout = io.TextIOWrapper(raw, encoding="utf-8", newline="\n")
    monkeypatch.setattr(termui, "isatty", lambda _: True)
    monkeypatch.setattr(termui, "_default_text_stdout", lambda: stdout)
    monkeypatch.setattr(shutil, "which", lambda _: None)
    monkeypatch.setenv("PAGER", "archbench-missing-pager")

    click.echo_via_pager(iter(("alpha ", "beta")))
    gc.collect()
    stdout.write("after pager\n")
    stdout.flush()

    assert raw.getvalue().splitlines() == [b"alpha beta", b"after pager"]
