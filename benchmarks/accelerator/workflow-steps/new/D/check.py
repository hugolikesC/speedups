"""Independent checks for the arcade relay generator and audit totals."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(cue) is int and 0 <= cue < n for cue in nxt)
    assert all(type(c) is int and 2 <= c + 10 <= 121 for c in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        cue, hits = query
        assert type(cue) is int and 0 <= cue < n
        assert type(hits) is int and horizon // 2 <= hits <= horizon
    assert not m or queries[0][1] == horizon
    return tuple(cue for cue, _ in queries)


def check_banks(nxt, cost):
    # Discover each regular rotation by following the light. Exactly one
    # cue pays a jackpot. Every welcome cue must lead into that same bank.
    base = 0
    while base < len(nxt):
        cue = base
        rotation = set()
        while cue not in rotation:
            rotation.add(cue)
            cue = nxt[cue]
        end = base + len(rotation)
        assert cue == base and rotation == set(range(base, end))
        assert sum(cost[c] + 10 >= 27 for c in rotation) == 1
        following = end
        while following < len(nxt) and nxt[following] < following:
            if following == end:
                assert nxt[following] in rotation
                assert cost[following] + 10 in (20, 25, 30)
            else:
                assert end <= nxt[following] < following
            following += 1
        base = following


def ledger(nxt, cost, query):
    cue, hits = query
    path = [cue]
    for _ in range(hits):
        path.append(nxt[path[-1]])
    issued = sum(cost[position] + 10 for position in path[:-1])
    return path[-1], issued - 10 * hits


def hand_example():
    # Welcome, then two waves on two cabinets. The five rewards are
    # 20, 4, 7, 5 and 38 tickets. Funding covers 50 of the 74 tickets.
    nxt = (2, 3, 1, 0, 0)
    cost = (-6, -5, -3, 28, 10)
    queries = ((4, 5), (0, 3), (3, 0), (0, 4), (4, 5))
    assert direct(nxt, cost, queries) == ((0, 24), (3, -14), (3, 0), (0, 14), (0, 24))


def main():
    hand_example()
    for seed in (-19, 0, 52):
        for n in range(1, 81):
            m = (7 * n + seed) % 29
            horizon = (17 * n + 13 * seed) % 41
            data = generate(seed, n, m, horizon)
            starts = schema(data, n, m, horizon)
            alternate = generate(seed, n, m, horizon + 1)
            assert data[:2] == alternate[:2]
            assert starts == schema(alternate, n, m, horizon + 1)
            assert data == generate(seed, n, m, horizon)
            nxt, cost, queries = data
            check_banks(nxt, cost)
            answers = direct(*data)
            assert type(answers) is tuple
            assert all(type(a) is tuple and len(a) == 2 and
                       type(a[0]) is type(a[1]) is int for a in answers)
            assert answers == tuple(ledger(nxt, cost, q) for q in queries)

    # Generation only at the largest horizon.
    n, m, horizon = 2041, 521, 10**15
    long_run = generate(77, n, m, horizon)
    starts = schema(long_run, n, m, horizon)
    check_banks(*long_run[:2])
    assert long_run == generate(77, n, m, horizon)
    zero = generate(77, n, m, 0)
    assert long_run[:2] == zero[:2] and starts == schema(zero, n, m, 0)
    assert len(set(starts)) > 1 and len({hits for _, hits in long_run[2]}) > 1
    changed = generate(78, n, m, horizon)
    assert all(a != b for a, b in zip(long_run, changed))
    print("Passed the hand example, 240 small instances and large-horizon generation.")


if __name__ == "__main__":
    main()
