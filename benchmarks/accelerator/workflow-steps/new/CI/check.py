"""Check guide card transitions, distances and reproducible preview requests."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(inputs, n, m, horizon):
    assert type(inputs) is tuple and len(inputs) == 3
    nxt, cost, queries = inputs
    assert all(type(seq) is tuple for seq in inputs)
    assert len(nxt) == len(cost) == n and len(queries) == m
    for card, (target, distance) in enumerate(zip(nxt, cost)):
        assert type(target) is int and 0 <= target < n
        assert type(distance) is int and 0 <= distance <= 165
        assert (target == card) == (distance == 0)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        card, steps = query
        assert type(card) is int and 0 <= card < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon
    return nxt, cost, tuple(card for card, _ in queries)


def compare(inputs, expected=None):
    nxt, cost, queries = inputs
    cards = tuple(zip(nxt, cost))
    replies = direct(nxt, cost, queries)
    assert type(replies) is tuple and len(replies) == len(queries)
    for (state, remaining), reply in zip(queries, replies):
        assert type(reply) is tuple and len(reply) == 2
        assert type(reply[0]) is type(reply[1]) is int
        legs = []
        while remaining:
            state, length = cards[state]
            legs.append(length)
            remaining -= 1
        assert reply == (state, sum(legs))
    if expected is not None:
        assert replies == expected


def check():
    # A full return tour covers 15 + 37 + 37 + 15 decimetres. Two rooms
    # on the one-way tour share the final 42 decimetres before the exit.
    compare(((2, 0, 3, 1, 6, 6, 7, 7), (15, 15, 37, 37, 30, 53, 42, 0),
             ((0, 3), (2, 4), (4, 4), (5, 2), (6, 0), (7, 3), (0, 3))),
            ((1, 89), (2, 104), (7, 72), (7, 95), (6, 0), (7, 0), (1, 89)))

    for seed in (-457, 0, 1, 17, 702, 2**71 + 39):
        for n, m in ((1, 12), (2, 1), (3, 4), (8, 0), (19, 19), (22, 9),
                     (51, 15), (97, 13), (123, 22), (270, 24)):
            fixed = None
            for horizon in (0, 1, 2, 11, 32):
                inputs = generate(seed, n, m, horizon)
                current = schema(inputs, n, m, horizon)
                if fixed is None:
                    fixed = current
                assert current == fixed
                assert inputs == generate(seed, n, m, horizon)
                compare(inputs)
            large = generate(seed, n, m, 10**15)
            assert schema(large, n, m, 10**15) == fixed
            assert large == generate(seed, n, m, 10**15)

    first = generate(81, 1440, 326, 10**15)
    second = generate(112, 1440, 326, 10**15)
    assert all(a != b for a, b in zip(first, second))
    for inputs in (first, second):
        nxt, cost, starts = schema(inputs, 1440, 326, 10**15)
        assert 0 in cost and any(x > 0 for x in cost)
        assert len(set(starts)) > 1
        assert len(set(k for _, k in inputs[2])) > 1
        assert len(set(nxt)) < len(nxt)
        # Each outward leg with a following outward card has a matching
        # return card with identical distance and reversed direction.
        outward = [i for i, target in enumerate(nxt) if target == i + 2 and nxt[i + 1] < i + 1]
        assert outward
        for i in outward:
            assert cost[i] == cost[i + 1]
            assert nxt[i + 3] == i + 1
            assert cost[i + 2] == cost[i + 3]


if __name__ == "__main__":
    check()
