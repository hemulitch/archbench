import io
import os
import sys

import click
import pytest
from click.testing import CliRunner


@click.command()
def write_both():
    os.write(1, b"descriptor-out\n")
    os.write(2, b"descriptor-err\n")
    click.echo("python-out")
    click.echo("python-err", err=True)


def test_fd_mode_captures_python_and_descriptor_output():
    result = CliRunner(capture="fd").invoke(write_both)
    assert result.exit_code == 0
    assert sorted(result.stdout.splitlines()) == ["descriptor-out", "python-out"]
    assert sorted(result.stderr.splitlines()) == ["descriptor-err", "python-err"]


def test_sys_mode_excludes_direct_descriptor_writes(capfd):
    result = CliRunner(capture="sys").invoke(write_both)
    assert result.exit_code == 0
    assert result.stdout == "python-out\n"
    assert result.stderr == "python-err\n"
    host = capfd.readouterr()
    assert host.out == "descriptor-out\n"
    assert host.err == "descriptor-err\n"


def test_default_capture_has_no_fileno():
    @click.command()
    def get_fileno():
        sys.stdout.fileno()

    result = CliRunner().invoke(get_fileno)
    assert isinstance(result.exception, io.UnsupportedOperation)


def test_rejects_an_unknown_capture_mode():
    with pytest.raises(ValueError):
        CliRunner(capture="unknown")
