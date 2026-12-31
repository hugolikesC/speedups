"""Validate the case format, phase structure and selected exact answers."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def reference(values, request):
    l, r = request
    window = values[l:r]
    if not window:
        return None, None, 0
    return min(window), max(window), sum(window)


def check():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    empty = (None, None, 0)
    indexed = {}
    large = 0
    for triple in batch:
        assert type(triple) is tuple and len(triple) == 3
        label, values, requests = triple
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in indexed
        assert type(values) is tuple and len(values) <= 4096
        assert type(requests) is tuple and 0 < len(requests) <= 240
        n = len(values)
        assert all(type(x) is int and -(2**31) <= x < 2**31 for x in values)
        runs = 0
        active = False
        for pair in requests:
            assert type(pair) is tuple and len(pair) == 2
            l, r = pair
            assert type(l) is int and type(r) is int and 0 <= l <= r <= n
            if l != r:
                assert 3 * (r - l) >= 2 * n
                if not active:
                    runs += 1
            active = l != r

        gaps = tuple((l, r) for l, r in requests if l == r)
        spans = tuple((l, r) for l, r in requests if l < r)
        assert len(gaps) > len(spans)
        assert gaps[0] == requests[0] and gaps[-1] == requests[-1]
        assert (0, 0) in gaps and (n, n) in gaps
        assert all(reference(values, q) == empty for q in gaps)
        assert runs == (0 if not n else 2 if label == "two_waves" else 1)
        if n >= 4000 and len(set(spans)) >= 96:
            large += 1
        indexed[label] = values, requests, gaps, spans
    assert large >= 2

    # The controls differ only in where the same burst starts.
    values, _, gaps, spans = indexed["middle"]
    assert len(gaps) == 152 and len(spans) == 64
    for name, start in (("early", 8), ("middle", 76), ("late", 144)):
        data, requests, idle, busy = indexed[name]
        assert (data, idle, busy) == (values, gaps, spans)
        assert requests == gaps[:start] + spans + gaps[start:]
    for l, r in spans:
        a, b = values[l], values[r - 1]
        assert reference(values, (l, r)) == (a, b, (a + b) * (r - l) // 2)

    low, high = -2147483648, 2147483647
    values, requests, _, _ = indexed["opposites"]
    assert tuple(reference(values, q) for q in requests) == (
        (empty,) * 5 + ((low, high, 6),) + (empty,) * 3
    )
    for name, x in (("single", low), ("high_plateau", high), ("low_plateau", low)):
        values, _, _, spans = indexed[name]
        for l, r in spans:
            assert reference(values, (l, r)) == (x, x, x * (r - l))

    values, _, _, spans = indexed["trim_edges"]
    assert tuple(reference(values, q) for q in spans) == (
        (low, high, -1), (0, high, high), (0, 0, 0), (low, 0, low), (low, high, -1)
    )
    values, _, _, spans = indexed["one_spike"]
    assert spans == ((0, 4096),) and reference(values, spans[0]) == (low, high, -2048)

    values, _, _, spans = indexed["nested"]
    assert len(spans) == 96
    initial = sum(values)
    for i, span in enumerate(spans):
        assert reference(values, span) == (low + i, high - i, initial + i)

    values, requests, gaps, spans = indexed["two_waves"]
    assert len(spans) == 96 and requests[96:144] == gaps[48:96]
    assert len({r - l for l, r in spans}) == 1
    assert reference(values, spans[0])[2] != reference(values, spans[48])[2]


if __name__ == "__main__":
    check()
    print("All 12 stress cases passed")
