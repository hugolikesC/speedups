"""Check the strips, scan budget and cumulative reports on synthetic inputs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def inspect(n):
    result = example(n)
    assert type(result) is tuple and len(result) == 2 and result == example(n)
    rows, requests = result
    assert type(rows) is tuple and len(rows) == 8 * n <= 32768
    assert type(requests) is tuple and len(requests) == 768 == len(set(requests))
    for items, size in ((rows, 2), (requests, 4)):
        for item in items:
            assert type(item) is tuple and len(item) == size
            assert all(type(x) is int and -(1 << 31) <= x < 1 << 31 for x in item)

    strips = []
    previous = 0
    for offset in range(0, len(requests), 256):
        left, right = requests[offset][:2]
        assert previous <= left < right <= len(rows)
        previous = right
        strip = rows[left:right]
        strips.append(strip)
        counts, sums = [0] * 256, [0] * 256
        for key, weight in strip:
            assert 0 <= key < 256 and 0 <= key - weight < 256
            counts[key] += 1
            sums[key] += weight
        count = total = 0
        for level in range(256):
            assert requests[offset + level] == (left, right, 0, level + 1)
            count += counts[level]
            total += sums[level]
            matched = [w for k, w in strip if 0 <= k < level + 1]
            assert (count, total) == (len(matched), sum(matched))
    assert requests[0][0] == 0 and previous == len(rows)
    long = [(l, r) for l, r, lo, hi in requests if r - l > 32 and lo < hi]
    if not long:
        return tuple(strips), None
    visits = sum(r - l for l, r in long)
    span = max(r for _, r in long) - min(l for l, _ in long)
    return tuple(strips), visits - 3 * span


def check():
    assert inspect(1)[1] is None
    assert inspect(4)[1] is None
    assert inspect(127)[1] > 0
    before, excess = inspect(4095)
    after, at_limit = inspect(4096)
    assert before == after and sum(map(len, after)) == 384
    assert (excess, at_limit) == (24, 0)


if __name__ == "__main__":
    check()
