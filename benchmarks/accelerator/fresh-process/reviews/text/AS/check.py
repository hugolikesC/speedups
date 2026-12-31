"""Check the trace, motif coverage and the large case's filtering conditions."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worst import example


def check(n):
    payload = example(n)
    assert type(payload) is tuple and len(payload) == 2
    assert example(n) == payload
    data, requests = payload
    assert type(data) is bytes and len(data) == 8 * n <= 32768
    assert set(data) == {0, 255}
    assert type(requests) is tuple and 0 < len(requests) <= 1024
    assert len(set(requests)) == len(requests)

    windows = {}
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= len(data)
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert set(word) <= {0, 255}
        windows.setdefault((left, right), set()).add(word)

    width = min(128, 4 * n)
    m = min(9, width)
    first, last = (0, width), (len(data) - width, len(data))
    assert windows.keys() == {first, last}
    assert windows[first] == windows[last]
    assert len(windows[first]) == 2**m
    assert all(len(w) == m for w in windows[first])

    # Count overlapping starts independently in the two short windows.
    bins = tuple(
        Counter(data[i:i + m] for i in range(left, right - m + 1))
        for left, right in (first, last)
    )
    legal = width - m + 1
    assert sum(bins[0].values()) == legal
    assert len(bins[0]) == min(4, legal)
    assert bins[1] == {b"\xff" * m: legal}
    if n != 4096:
        return

    assert len(requests) == 1024 and 2 * legal == 240
    assert set(bins[0].values()) == {30}
    # Distinct sample and nonconstant input meet the planner's text_2 branch.
    assert len({q[2] for q in requests[:128]}) == 128
    assert sum(r - l + 1 - len(w) for l, r, w in requests) == 122_880
    assert 122_880 > 2 * len(data) + 16 * len(requests)
    groups = len(windows[first])
    starts = len(data) - m + 1
    assert groups * starts == 16_773_120 > 8 * (len(data) + 65536)
    assert groups * len(data) == 16_777_216
    for shift in range(m - 1):
        end = shift + starts
        pairs = Counter(zip(data[shift:end], data[shift + 1:end + 1]))
        assert len(pairs) == 4
        assert min(pairs.values()) >= 8158
        assert 8 * min(pairs.values()) > starts


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("All trace and operation count checks passed")
