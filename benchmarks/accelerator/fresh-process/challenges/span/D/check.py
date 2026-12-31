"""Check the challenge family and illustrate answers by direct slicing."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def direct(values, left, right):
    part = values[left:right]
    if not part:
        return None, None, 0
    return min(part), max(part), sum(part)


def check_windows(values, requests):
    n = len(values)
    assert (0, n) in requests and (n, n) in requests and (0, 0) in requests
    if n <= 9:
        assert all((l, r) in requests for r in range(n + 1) for l in range(r + 1))
    whole = direct(values, 0, n)
    for l, r in requests:
        if l == r:
            assert direct(values, l, r) == (None, None, 0)
        if r == l + 1:
            assert direct(values, l, r) == (values[l],) * 3

    cuts = {l for l, r in requests if l == r and 0 < l < n}
    for power in range(11):
        width = 1 << power
        for tail in (width - 1, width, width + 1):
            if 0 < tail < n:
                assert n - tail in cuts
    for c in cuts:
        for q in ((0, c), (c, n), (c - 1, c), (c, c + 1), (c - 1, c + 1)):
            assert q in requests
        a, b, x = direct(values, 0, c)
        d, e, y = direct(values, c, n)
        assert (min(a, d), max(b, e), x + y) == whole


def main():
    batch = tuple(cases())
    assert len(batch) == 12 and tuple(cases()) == batch
    datasets = {}
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, values, requests = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in datasets
        assert type(values) is tuple and len(values) <= 4096
        assert all(type(v) is int and -2147483648 <= v <= 2147483647 for v in values)
        assert type(requests) is tuple and 0 < len(requests) <= 240
        for q in requests:
            assert type(q) is tuple and len(q) == 2
            l, r = q
            assert type(l) is int and type(r) is int and 0 <= l <= r <= len(values)
        check_windows(values, requests)
        datasets[label] = values

    low, high = -2147483648, 2147483647
    assert direct(datasets["empty"], 0, 0) == (None, None, 0)
    assert direct(datasets["opposites"], 0, 2) == (low, high, -1)
    assert direct(datasets["short_31"], 0, 31) == (high, high, 31 * high)
    assert direct(datasets["spill_33"], 0, 33) == (low, high, 32 * low + high)
    assert direct(datasets["spill_257"], 0, 257) == (low, high, -128)
    assert datasets["spill_33"][:-1] == datasets["aligned_32"]
    assert datasets["aligned_4096"][:-1] == datasets["short_4095"]
    big = datasets["aligned_4096"]
    assert direct(big, 4094, 4096) == (low, high, -1)
    assert sum(1 for _, v, q in batch if len(v) >= 2048 and len(q) == 240) >= 2
    print("Passed", len(batch), "cases and", sum(len(q) for _, _, q in batch), "requests")


if __name__ == "__main__":
    main()
