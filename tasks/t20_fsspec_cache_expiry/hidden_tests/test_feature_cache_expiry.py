import os
import time

import fsspec
import pytest


@pytest.mark.parametrize("expiry_time", [0, 60])
def test_feature_expire_cache_files(tmp_path, expiry_time):
    source = tmp_path / "source"
    source.mkdir()
    storage = tmp_path / "cache"
    fs = fsspec.filesystem(
        "simplecache", target_protocol="file", cache_storage=str(storage),
        same_names=True, skip_instance_cache=True,
    )
    for name in ("old", "recent"):
        backing_file = source / name
        backing_file.write_text(name)
        with fs.open(str(backing_file), "rb") as cached:
            assert cached.read() == name.encode()

    now = time.time()
    os.utime(storage / "old", (now - 3600, now - 3600))
    os.utime(storage / "recent", (now + 3600, now + 3600))
    fs.clear_expired_cache(expiry_time=expiry_time)

    assert not (storage / "old").exists()
    assert (storage / "recent").read_text() == "recent"
    with fs.open(str(source / "old"), "rb") as reopened:
        assert reopened.read() == b"old"


@pytest.mark.parametrize("kwargs", [{}, {"expiry_time": -1}])
def test_feature_requires_nonnegative_expiry(tmp_path, kwargs):
    fs = fsspec.filesystem(
        "simplecache", target_protocol="file", cache_storage=str(tmp_path),
        skip_instance_cache=True,
    )
    with pytest.raises(ValueError):
        fs.clear_expired_cache(**kwargs)
