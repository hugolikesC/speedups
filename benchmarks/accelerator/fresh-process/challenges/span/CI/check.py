"""Validate the generated batches and illustrate the range answers."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(values, requests):
    def scan(left, right):
        if left == right:
            return None, None, 0
        smallest = largest = values[left]
        total = 0
        for i in range(left, right):
            value = values[i]
            if value < smallest:
                smallest = value
            if value > largest:
                largest = value
            total += value
        return smallest, largest, total

    return tuple(scan(left, right) for left, right in requests)


def check():
    batches = tuple(cases())
    assert len(batches) == 12 and batches == tuple(cases())
    labels = set()
    large = 0
    for batch in batches:
        assert type(batch) is tuple and len(batch) == 3
        label, values, queries = batch
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in labels
        labels.add(label)
        assert type(values) is tuple and len(values) <= 4096
        assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in values)
        assert type(queries) is tuple and len(queries) <= 240
        for pair in queries:
            assert type(pair) is tuple and len(pair) == 2
            left, right = pair
            assert type(left) is int and type(right) is int
            assert 0 <= left <= right <= len(values)

        if len(values) >= 4000 and len(queries) == 240:
            large += 1
            assert all(2 * (r - l) > len(values) for l, r in queries)
            resets = 0
            for (a, b), (c, d) in zip(queries, queries[1:]):
                if c < a or d < b:
                    resets += 1
                else:
                    assert a < c and b < d
                    assert 10 * (b - c) >= 9 * max(b - a, d - c)
            assert 1 <= resets <= 2

        sample = queries if len(queries) < 16 else queries[::19] + queries[-1:]
        # Always check the two windows on either side of a rewind.
        for before, after in zip(queries, queries[1:]):
            if after[0] < before[0] or after[1] < before[1]:
                sample += (before, after)
        for (l, r), answer in zip(sample, reference(values, sample), strict=True):
            segment = values[l:r]
            assert answer == (min(segment, default=None), max(segment, default=None),
                              sum(segment))
        if label == "expire":
            low, high = -(1 << 31), (1 << 31) - 1
            assert reference(values, queries) == (
                (low, 7, low + 10),
                (-4, high, high + 10),
                (-9, high, high - 6),
                (-9, high, high - 5),
                (low, 7, low + 10),
                (low, high, 8),
                (None, None, 0),
            )
    assert "expire" in labels and large >= 2


if __name__ == "__main__":
    check()
    print("All 12 batches passed")
