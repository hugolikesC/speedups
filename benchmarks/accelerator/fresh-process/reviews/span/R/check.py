"""Check the window geometry and reconstruct answers around a common cut."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def running(xs):
    low, high, total = 1 << 31, -(1 << 31), 0
    result = []
    for x in xs:
        low = min(low, x)
        high = max(high, x)
        total += x
        result.append((low, high, total))
    return result


def check(n):
    pair = example(n)
    assert type(pair) is tuple and len(pair) == 2 and pair == example(n)
    values, requests = pair
    assert type(values) is tuple and 1 <= len(values) <= 32768
    assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in values)
    assert type(requests) is tuple and 1 <= len(requests) <= 1024
    assert len(set(requests)) == len(requests)
    cut = len(values) // 2
    for span in requests:
        assert type(span) is tuple and len(span) == 2
        l, r = span
        assert type(l) is type(r) is int
        assert 0 <= l < cut < r <= len(values) and r - l > 32
        assert values[(l + r) // 2] > 20

    # No adjacent pair can share a monotone sweep in either direction.
    for (a, b), (c, d) in zip(requests, requests[1:]):
        assert (a - c) * (b - d) < 0
    visits = sum(r - l for l, r in requests)
    if n in (1, 4):
        assert visits <= 6 * len(values)
    if n in (127, 4096):
        assert visits > 6 * len(values)

    start = min(l for l, _ in requests)
    stop = max(r for _, r in requests)
    left = running(values[i] for i in range(cut - 1, start - 1, -1))
    right = running(values[i] for i in range(cut, stop))
    for l, r in requests:
        a, b, s = left[cut - l - 1]
        c, d, t = right[r - cut - 1]
        part = values[l:r]
        assert (min(a, c), max(b, d), s + t) == (min(part), max(part), sum(part))

    if n == 4096:
        assert (len(values), len(requests), visits) == (32768, 1024, 216064)
        before = sum(r - l for l, r in requests[:932])
        l, r = requests[932]
        assert before <= 6 * len(values) < before + r - l
        assert len(left) + len(right) == 273
        assert len(values) + 16 * (len(values) // 16) + 32 * len(requests) == 98304


if __name__ == "__main__":
    for n in (1, 4, 127, 4096):
        check(n)
    print("All four sizes passed, including every reconstructed answer.")
