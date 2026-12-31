"""Check command geometry, exact tick durations and large clock scaling."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_schema(data, n, horizon):
    assert type(data) is tuple and len(data) == 2
    h, rows = data
    assert type(h) is int and h == horizon
    assert type(rows) is tuple and len(rows) == n
    for row in rows:
        assert type(row) is tuple and len(row) == 3
        a, b, force = row
        assert all(type(v) is int for v in row)
        assert 0 <= a <= b <= h and 0 < abs(force) <= 1000000
    # Reversals have equal nominal widths. Rounding can cost one tick.
    for i in range(1, n, 2):
        a, b, force = rows[i - 1]
        c, d, opposite = rows[i]
        assert b <= c and force == -opposite
        assert abs((b - a) - (d - c)) <= 1


def reference(horizon, events):
    counts = {}
    for tick in range(horizon):
        net = sum(force for a, b, force in events if a <= tick < b)
        counts[net] = counts.get(net, 0) + 1
    return tuple(sorted(counts.items()))


def compare(horizon, events):
    result = direct(horizon, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair) and pair[1] > 0
    assert result == reference(horizon, events)
    assert sum(ticks for _, ticks in result) == horizon
    assert sum(f * ticks for f, ticks in result) == sum((b-a) * f for a, b, f in events)
    return result


def hand_examples():
    # Ticks zero and eleven are idle. The five intervening two-tick spans
    # have forces 1200, 600, -1800, -600 and 600 in that order.
    pair = ((1, 5, 1200), (5, 9, -1200), (3, 7, -600), (7, 11, 600))
    assert compare(12, pair) == ((-1800, 2), (-600, 2), (0, 2), (600, 4), (1200, 2))
    opposed = ((0, 4, 900), (4, 8, -900), (0, 4, -900), (4, 8, 900))
    assert compare(8, opposed) == ((0, 8),)
    assert compare(3, ((0, 3, -200), (1, 1, 100))) == ((-200, 3),)


def long_clock():
    data = generate(301, 4096, 10**15)
    check_schema(data, 4096, 10**15)
    assert data == generate(301, 4096, 10**15)
    assert data != generate(302, 4096, 10**15)
    rows = data[1]
    assert all(0 < a < b < 10**15 for a, b, _ in rows)
    assert any(abs(w) != abs(rows[0][2]) for _, _, w in rows)
    latest = 0
    overlaps = gaps = 0
    for start, stop, _ in sorted(rows):
        if start < latest:
            overlaps += 1
        if latest and start > latest:
            gaps += 1
        latest = max(latest, stop)
    assert overlaps and gaps


if __name__ == "__main__":
    hand_examples()
    count = 0
    for seed in (0, 1, -43, 195, 2**42 + 7):
        for n in (0, 1, 2, 3, 4, 7, 15, 28, 55, 121):
            for horizon in (0, 1, 2, 7, 23, 71):
                data = generate(seed, n, horizon)
                check_schema(data, n, horizon)
                assert data == generate(seed, n, horizon)
                compare(*data)
                count += 1
    long_clock()
    print(count, "tiny cases, hand examples and large time generation passed")
