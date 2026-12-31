"""Verify wrapping independently by rebuilding each line from scratch."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _bulletin, _line_table, direct, generate


def check_shape(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and type(cost) is tuple and len(nxt) == len(cost) == n
    assert all(type(word) is int and 0 <= word < n for word in nxt)
    assert all(type(delta) is int and -1000000 <= delta <= 1000000 for delta in cost)
    assert type(queries) is tuple and len(queries) == m
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon


def wrap(widths, measure, start):
    # Begin with a full-size space before each additional word. A line
    # may exceed the measure by at most three pixels per existing space.
    pos = (start + 1) % len(widths)
    natural = widths[start]
    gaps = 0
    while True:
        proposed = natural + 6 + widths[pos]
        if proposed - measure > 3 * (gaps + 1):
            return pos, measure - natural
        gaps += 1
        natural = proposed
        pos = (pos + 1) % len(widths)


def replay(widths, measure, queries):
    result = []
    for pos, remaining in queries:
        change = 0
        while remaining:
            pos, delta = wrap(widths, measure, pos)
            change += delta
            remaining -= 1
        result.append((pos, change))
    return tuple(result)


def hand_example():
    # The first line uses 90 pixels of ink and two six-pixel spaces.
    # Contract by two, then traverse the three-line cycle worth 97.
    widths = (30, 28, 32, 42, 15, 38)
    nxt, cost = _line_table(widths, 100)
    assert nxt == (3, 3, 5, 5, 1, 1)
    assert cost == (-2, 34, -1, 37, 5, 26)
    queries = ((0, 1), (0, 4), (2, 2), (4, 3), (5, 0), (0, 4))
    expected = ((3, -2), (3, 95), (1, 25), (5, 76), (5, 0), (3, 95))
    assert direct(nxt, cost, queries) == replay(widths, 100, queries) == expected
    assert _line_table((47, 50), 100) == ((0, 1), (-3, -3))


def small_cases():
    sizes = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 16, 17, 21, 37, 63, 101)
    case = 0
    for seed in range(-5, 7):
        for n in sizes:
            m = (17 * case + 9) % 31
            horizon = (13 * case) % 40
            data = generate(seed, n, m, horizon)
            check_shape(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            nxt, cost, queries = data
            other = generate(seed, n, m, horizon + 7)
            check_shape(other, n, m, horizon + 7)
            assert other[:2] == (nxt, cost)
            assert [x for x, _ in other[2]] == [x for x, _ in queries]

            widths, measure, _ = _bulletin(seed, n)
            assert len(widths) == n and 0 < min(widths) <= max(widths)
            assert 2 * max(widths) + 3 <= measure
            for i in range(n):
                assert (nxt[i], cost[i]) == wrap(widths, measure, i)
            got = direct(*data)
            assert type(got) is tuple and got == replay(widths, measure, queries)
            assert all(type(pair) is tuple and all(type(x) is int for x in pair)
                       for pair in got)
            case += 1
    assert case >= 180


def large_horizon():
    # Generate only. No line skips are executed at these horizons.
    n, m = 2048, 3072
    data = generate(59, n, m, 10**15)
    check_shape(data, n, m, 10**15)
    assert data == generate(59, n, m, 10**15)
    nxt, cost, queries = data
    assert min(cost) < 0 < max(cost) and 1 < len(set(nxt)) < n
    assert len({x for x, _ in queries}) > 1
    assert len({steps for _, steps in queries}) > 1
    zero = generate(59, n, m, 0)
    check_shape(zero, n, m, 0)
    assert zero[:2] == data[:2]
    assert [x for x, _ in zero[2]] == [x for x, _ in queries]
    varied = generate(60, n, m, 10**15 - 1)
    check_shape(varied, n, m, 10**15 - 1)
    assert varied[0] != nxt and varied[1] != cost
    check_shape(generate(17, 1, 0, 10**15), 1, 0, 10**15)
    check_shape(generate(17, 1, 1, 10**15), 1, 1, 10**15)


if __name__ == "__main__":
    hand_example()
    small_cases()
    large_horizon()
