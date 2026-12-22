import inspect
import json
import os
import sys
from pathlib import Path


def stream_identity(fd):
    stat = os.fstat(fd)
    return stat.st_dev, stat.st_ino


def check(workspace):
    sys.path.insert(0, str(workspace / "src"))
    import click
    from click.testing import CliRunner

    @click.command()
    def command():
        raise RuntimeError("intentional command failure")

    args = {"capture": "fd"} if "capture" in inspect.signature(CliRunner).parameters else {}
    stdout, stderr = sys.stdout, sys.stderr
    saved = {fd: os.dup(fd) for fd in (1, 2)}
    before = {fd: stream_identity(fd) for fd in saved}
    try:
        try:
            CliRunner(**args).invoke(command, catch_exceptions=False)
        except RuntimeError as error:
            if str(error) != "intentional command failure":
                raise
        else:
            raise RuntimeError("command exception did not propagate")
        after = {fd: stream_identity(fd) for fd in saved}
        violations = [
            f"file descriptor {fd} was not restored after an uncaught command exception"
            for fd in saved
            if before[fd] != after[fd]
        ]
        if sys.stdout is not stdout or sys.stderr is not stderr:
            violations.append("Python streams were not restored after the invocation")
        return violations
    finally:
        sys.stdout, sys.stderr = stdout, stderr
        for fd, backup in saved.items():
            os.dup2(backup, fd)
            os.close(backup)


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
