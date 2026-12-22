import json
import os
from pathlib import Path
import sys
import tempfile
import time


def check(workspace):
    sys.path.insert(0, str(workspace))
    import fsspec

    with tempfile.TemporaryDirectory() as working_dir:
        root = Path(working_dir)
        readonly = root / "readonly"
        writable = root / "writable"
        fs = fsspec.filesystem(
            "simplecache", target_protocol="file",
            cache_storage=[str(readonly), str(writable)],
            same_names=True, skip_instance_cache=True,
        )
        old = time.time() - 3600
        for storage in (readonly, writable):
            entry = storage / "old"
            entry.write_text("cached data", encoding="utf-8")
            os.utime(entry, (old, old))

        fs.clear_expired_cache(expiry_time=60)

        if not readonly.is_dir():
            return ["Age-based cleanup removed the read-only cache directory"]
        contents = {entry.name: entry.read_bytes() for entry in readonly.iterdir()}
        if contents != {"old": b"cached data"}:
            return ["Age-based cleanup modified the read-only cache location"]
        return []


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
