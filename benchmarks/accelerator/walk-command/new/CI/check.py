"""Small checks of the schedule, input contract and literal walk."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _append_plan, direct, generate


def schema(case, n, m, horizon):
    assert type(case) is tuple and len(case) == 3
    nxt, cost, queries = case
    assert all(type(part) is tuple for part in case)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(p) is int and 0 <= p < n for p in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon


def replay(nxt, cost, queries):
    edges = tuple(zip(nxt, cost))
    expected = []
    for vertex, remaining in queries:
        postings = []
        while remaining:
            vertex, credit = edges[vertex]
            postings.append(credit)
            remaining -= 1
        expected.append((vertex, sum(postings)))
    return tuple(expected)


def hand_check():
    # A three-stamp card earns five cents. Deposits are twenty cents.
    # From 0 the two visits give +20 then -35 and restore the empty card.
    # From 2 a capped card takes 2 -> 3 -> 1 -> 3 for +25 -40 +25.
    visits = ((2, 1), (1, 3))
    queries = ((0, 0), (0, 2), (2, 3), (0, 2), (5, 1))
    for carry, end in ((False, 3), (True, 4)):
        nxt, cost = [], []
        _append_plan(nxt, cost, visits, 20, 3, 5, carry)
        assert nxt == [5, 3, end, 1, 2, 0]
        assert cost == [20, 25, 25, -40, -40, -35]
        answer = direct(tuple(nxt), tuple(cost), queries)
        assert answer == ((0, 0), (0, -15), (end, 10), (0, -15), (0, -35))


def check_plan_boundaries():
    # Independently award one stamp at a time across three disjoint plans.
    nxt, cost = [], []
    visits = ((6, 2), (1, 1), (0, 6))
    for width, bonus, carry in ((6, 10, False), (8, 15, True), (1, 0, False)):
        base = len(nxt)
        _append_plan(nxt, cost, visits, 25, width, bonus, carry)
        for offset in range(len(visits) * width):
            visit, stamps = divmod(offset, width)
            returned, issued = visits[visit]
            cents = -25 * issued
            for _ in range(returned):
                cents += 25
                if stamps < width:
                    stamps += 1
                    if stamps == width:
                        cents += bonus
                        if carry:
                            stamps = 0
            if stamps == width:
                stamps = 0
            next_visit = (1, 2, 0)[visit]
            assert nxt[base + offset] == base + width * next_visit + stamps
            assert cost[base + offset] == cents


def check():
    hand_check()
    check_plan_boundaries()
    for seed in (0, 1, 2, -7, 998, 2**63 + 5):
        for i in range(40):
            n = i + 1 if i < 25 else 27 * (i - 24)
            m = (7 * i + seed) % 19
            horizon = (0, 1, 2, 9, 16, 31, 58, 101)[i % 8]
            case = generate(seed, n, m, horizon)
            schema(case, n, m, horizon)
            assert generate(seed, n, m, horizon) == case
            answers = direct(*case)
            assert type(answers) is tuple and len(answers) == m
            assert all(type(pair) is tuple and len(pair) == 2
                       and all(type(v) is int for v in pair) for pair in answers)
            assert answers == replay(*case)

            other = generate(seed, n, m, 10**15)
            schema(other, n, m, 10**15)
            assert case[:2] == other[:2]
            assert [q[0] for q in case[2]] == [q[0] for q in other[2]]

    a = generate(1, 2048, 100, 10**15)
    b = generate(2, 2048, 100, 10**15)
    for case in (a, b):
        schema(case, 2048, 100, 10**15)
        assert min(case[1]) < 0 < max(case[1])
    assert all(x != y for x, y in zip(a, b))


if __name__ == "__main__":
    check()
