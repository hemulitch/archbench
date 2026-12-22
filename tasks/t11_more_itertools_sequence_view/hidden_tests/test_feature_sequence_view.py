from collections import deque
from collections.abc import Sequence

import pytest

from more_itertools import SequenceView


@pytest.mark.parametrize(
    "index",
    [slice(1, 5), slice(None, None, -1), slice(-1, -6, -2), slice(-10, -1, 2), slice(8, 10)],
)
def test_slices_a_deque(index):
    values = list(range(6))
    result = SequenceView(deque(values))[index]
    assert isinstance(result, list)
    assert result == values[index]


class IndexOnly(Sequence):
    def __init__(self, values):
        self.values = values

    def __len__(self):
        return len(self.values)

    def __getitem__(self, index):
        if isinstance(index, slice):
            raise TypeError("integer indexes only")
        return self.values[index]


def test_slices_an_index_only_sequence_after_underlying_values_change():
    values = [1, 2, 3, 4]
    view = SequenceView(IndexOnly(values))
    values[1] = 5
    assert view[:3:2] == [1, 3]
    assert view[1:-1] == [5, 3]
