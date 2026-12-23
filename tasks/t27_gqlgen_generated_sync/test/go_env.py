import os
from pathlib import Path


def go_env():
    return {
        **os.environ,
        "GOTOOLCHAIN": "go1.23.6",
        "GOCACHE": os.environ.get("GOCACHE", str(Path(__file__).with_name(".gocache"))),
        "GOPROXY": "off",
        "GOWORK": "off",
    }
