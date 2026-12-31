"""Verify the analytic cases using independently discovered orbits."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def find_orbit(nxt, cost, start):
    first = {}
    path = []
    prefix = [0]
    state = start
    while state not in first:
        first[state] = len(path)
        path.append(state)
        prefix.append(prefix[-1] + cost[state])
        state = nxt[state]
    return path, prefix, first[state]


def answer(orbit, steps):
    path, prefix, first_cycle = orbit
    if steps < len(path):
        return path[steps], prefix[steps]
    turns, extra = divmod(steps - first_cycle, len(path) - first_cycle)
    end = first_cycle + extra
    return path[end], prefix[end] + turns * (prefix[-1] - prefix[first_cycle])


def check_pair(pair, n):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and 0 <= pair[0] < n
    assert type(pair[1]) is int


def verify(case):
    assert type(case) is tuple and len(case) == 5
    label, nxt, cost, queries, expected = case
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 40
    assert type(nxt) is type(cost) is type(queries) is type(expected) is tuple
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(v) is int and -1000000 <= v <= 1000000 for v in cost)
    assert len(queries) == len(expected) <= 64

    orbits = {}
    calculated = []
    touches_debit = False
    for q, result in zip(queries, expected):
        check_pair(q, n)
        check_pair(result, n)
        start, steps = q
        assert 0 <= steps <= 10**15
        if start not in orbits:
            orbits[start] = find_orbit(nxt, cost, start)
        actual = answer(orbits[start], steps)
        assert actual == result, (label, q, actual, result)
        calculated.append(actual)
        if nxt[start] == start and cost[start] < 0 and steps > 0:
            touches_debit = True
        if steps <= 5010:
            position = start
            total = 0
            for _ in range(steps):
                total += cost[position]
                position = nxt[position]
            assert (position, total) == result, (label, q)
    assert touches_debit and tuple(calculated) == expected


def main():
    suite = tuple(cases())
    assert len(suite) == 8 and len({case[0] for case in suite}) == 8
    assert suite == tuple(cases())
    for case in suite:
        verify(case)
    steps = {k for case in suite for _, k in case[3]}
    totals = {v for case in suite for _, v in case[4]}
    assert {0, 1, 10**15} <= steps
    assert {-(1 << 63), (1 << 63) - 1} <= totals
    assert min(totals) < -(1 << 63) and max(totals) >= 1 << 63
    assert any(len(set(case[3])) < len(case[3]) for case in suite)
    print(f"Verified eight cases and {sum(len(case[4]) for case in suite)} ordered answers")


if __name__ == "__main__":
    main()
