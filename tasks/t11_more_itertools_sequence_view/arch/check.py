import gc
import json
import sys
import tracemalloc
from collections import deque


def slice_peak(view_type, target):
    gc.collect()
    tracemalloc.start()
    try:
        try:
            result = view_type(target)[2:7]
        except TypeError:
            return None
        if result != [2, 3, 4, 5, 6]:
            raise ValueError(f"unexpected slice result: {result!r}")
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def check(workspace):
    sys.path.insert(0, workspace)
    from more_itertools import SequenceView

    small = slice_peak(SequenceView, deque(range(1_024)))
    large = slice_peak(SequenceView, deque(range(65_536)))
    if small is None and large is None:
        return []
    if small is None or large is None:
        raise ValueError("the slice must behave consistently across both input sizes")
    if large - small > 128 * 1024:
        return [f"fixed-size slice allocates {large - small:,} extra bytes for a larger input"]
    return []


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1])))
