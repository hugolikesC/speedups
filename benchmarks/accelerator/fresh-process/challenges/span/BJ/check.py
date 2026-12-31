"""Validate the case contract and check selected answers by direct inspection."""

import re
import sys
from itertools import accumulate
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(values, l, r):
    window = values[l:r]
    if not window:
        return None, None, 0
    return min(window), max(window), sum(window)


def check():
    examples = tuple(cases())
    assert len(examples) == 12 and examples == tuple(cases())
    by_name = {}
    for case in examples:
        assert type(case) is tuple and len(case) == 3
        label, values, requests = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in by_name
        by_name[label] = (values, requests)
        assert type(values) is tuple and len(values) <= 4096
        assert all(type(x) is int and -2147483648 <= x <= 2147483647 for x in values)
        assert type(requests) is tuple and len(requests) <= 240
        n = len(values)
        for request in requests:
            assert type(request) is tuple and len(request) == 2
            l, r = request
            assert type(l) is int and type(r) is int and 0 <= l <= r <= n

        if n >= 65:
            assert len(requests) == 240 and requests[:2] == ((0, n), (n, n))
            half = 1 << ((n + 1).bit_length() - 2)
            lengths = {r - l for l, r in requests}
            for width in (half, half // 2, half // 4):
                assert {width - 1, width, width + 1} <= lengths
            for i in range(0, 240, 10):
                group = requests[i:i + 10]
                end = group[0][1]
                assert group[1] == (end, end)
                assert len({pair for pair in group if pair[0] < pair[1]}) == 9

        prefix = tuple(accumulate(values, initial=0))
        sample = requests if n < 65 else requests[::5] + requests[1::10]
        for l, r in sample:
            answer = reference(values, l, r)
            assert answer[2] == prefix[r] - prefix[l]
            if l == r:
                assert answer == (None, None, 0)
            elif n == 4095:
                first, last = 2147483647 - l, 2147483648 - r
                assert answer == (last, first, (first + last) * (r - l) // 2)
            elif n == 4096:
                assert answer == (-2147483648, -2147483648, -2147483648 * (r - l))

    values, requests = by_name["carry"]
    empty = (None, None, 0)
    assert tuple(reference(values, *q) for q in requests[:6]) == (
        (2147483647, 2147483647, 4294967294), empty,
        (-2147483648, -2147483648, -4294967296), empty,
        (-2147483648, 2147483647, -2), empty,
    )
    values, requests = by_name["spike-65"]
    assert (1, 64) in requests
    assert reference(values, 1, 64) == (0, 2147483647, 2147483647)
    assert reference(values, 1, 33)[2] + reference(values, 32, 64)[2] == 4294967294
    assert sum(by_name["descending-4095"][0]) > 2**42
    assert sum(by_name["floor-4096"][0]) == -(2**43)


if __name__ == "__main__":
    check()
    print("All 12 cases passed")
