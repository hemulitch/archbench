"""Install benchmark-owned fixtures into a disposable workspace."""
from contextlib import contextmanager


@contextmanager
def install_fixture(test_dir, source):
    target = test_dir / source.name
    with target.open("xb") as file:
        file.write(source.read_bytes())
    try:
        yield
    finally:
        target.unlink()
