"""Independently compose doubled transitions and check ordered answers."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, nxt, cost, queries, expected = case
    assert type(label) is str and 1 <= len(label) <= 32
    assert label.isascii() and label.isprintable()
    assert all(type(x) is tuple for x in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert len(set(nxt)) < n  # At least two edges enter a shared state.
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    assert 1 <= len(queries) <= 64 and len(queries) == len(expected)
    for q, a in zip(queries, expected):
        for pair in (q, a):
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is int and 0 <= pair[0] < n
            assert type(pair[1]) is int
        assert 0 <= q[1] <= 10**15
        assert abs(a[1]) <= 1000000 * q[1]


def doubled(nxt, cost, jobs):
    # For each binary digit retain only its own transition and cost arrays.
    # No cycle discovery or branch special cases are used.
    places = [s for s, _ in jobs]
    totals = [0] * len(jobs)
    horizon = max(t for _, t in jobs)
    bit = 1
    while bit <= horizon:
        for i, (_, t) in enumerate(jobs):
            if t & bit:
                old = places[i]
                totals[i] += cost[old]
                places[i] = nxt[old]
        bit *= 2
        if bit <= horizon:
            cost = tuple(c + cost[j] for c, j in zip(cost, nxt))
            nxt = tuple(nxt[j] for j in nxt)
    return tuple(zip(places, totals))


def verify():
    batch = tuple(cases())
    assert len(batch) == 8
    assert len({entry[0] for entry in batch}) == 8
    assert len({entry[1] for entry in batch}) == 8
    huge = duplicate = zero = cheap = False
    outside = set()
    total = 0
    for case in batch:
        validate(case)
        label, nxt, cost, jobs, expected = case
        actual = doubled(nxt, cost, jobs)
        assert actual == expected, label
        assert doubled(nxt, cost, jobs[::-1]) == expected[::-1], label
        total += len(jobs)
        duplicate |= len(set(jobs)) < len(jobs)
        cheap |= sum(t for _, t in jobs) <= 8
        for (s, t), answer in zip(jobs, expected):
            huge |= t == 10**15
            zero |= t == 0
            if abs(answer[1]) > 2**63:
                outside.add(answer[1] > 0)
            if t <= 64:
                amount = 0
                for _ in range(t):
                    amount += cost[s]
                    s = nxt[s]
                assert answer == (s, amount), label
        if label == "junction-toll":
            assert actual[1] == actual[3] == (2, 11)
            assert actual[4] == actual[5] == (4, 24)
            assert actual[6] == actual[7] == (5, 1000024)
            assert actual[8] == actual[9] == (6, 24)
            assert actual[14] == actual[15]
        if label == "phase-gates":
            for a, b in zip(actual[::2], actual[1::2]):
                assert a[0] == b[0] and a[1] - b[1] == 102
        if label == "balanced-lap":
            for i in range(0, len(actual), 4):
                assert actual[i] == actual[i+1] == actual[i+2]
                assert actual[i][0] == actual[i+3][0]
                assert actual[i][1] - actual[i+3][1] == 44
        if label == "strided-ring":
            for i in range(0, len(actual), 10):
                for offset in (3, 6):
                    a, b, c = actual[i+offset:i+offset+3]
                    assert (a[0], b[0], c[0]) == (986, 1023, 36)
                    assert b[1] - a[1] == 2630 and c[1] - b[1] == 2815
                assert actual[i+4][1] - actual[i+1][1] == sum(cost[:1024])
    assert huge and duplicate and zero and cheap and outside == {False, True}
    print(f"OK, eight cases and {total} answers in original and reversed query order")


if __name__ == "__main__":
    verify()
