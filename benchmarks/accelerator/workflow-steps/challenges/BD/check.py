"""Check each answer by composing jumps, with literal replay at small sizes."""

from collections import Counter
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def doubled(nxt, cost, queries):
    # Process requests in reverse order. Keep only the current power of two.
    states = [x for x, _ in queries]
    totals = [0] * len(queries)
    jumps, weights = nxt, cost
    largest = max(k for _, k in queries)
    step = 1
    while step <= largest:
        for i, (_, k) in enumerate(queries):
            if k & step:
                x = states[i]
                totals[i] += weights[x]
                states[i] = jumps[x]
        step *= 2
        if step <= largest:
            weights = tuple(a + weights[y] for a, y in zip(weights, jumps))
            jumps = tuple(jumps[y] for y in jumps)
    return tuple(zip(states, totals))


def verify(record):
    assert type(record) is tuple and len(record) == 5
    label, nxt, cost, queries, expected = record
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 32
    assert all(type(t) is tuple for t in (nxt, cost, queries, expected))
    assert 1 <= len(nxt) == len(cost) <= 6000
    assert all(type(x) is int and 0 <= x < len(nxt) for x in nxt)
    assert all(type(w) is int and abs(w) <= 1000000 for w in cost)
    assert 1 <= len(queries) == len(expected) <= 64
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert 0 <= pair[0] < len(nxt)
    assert all(0 <= k <= 10**15 for _, k in queries)
    assert max(Counter(queries).values()) >= 2
    assert len(set(queries)) > len({x for x, _ in queries})
    assert doubled(nxt, cost, queries[::-1]) == expected[::-1], label

    repeated = {}
    for request, reply in zip(queries, expected):
        assert repeated.setdefault(request, reply) == reply
        x, steps = request
        if steps <= 5000:
            total = 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            assert (x, total) == reply, (label, request)


def main():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    for record in records:
        verify(record)
    indexed = {name: (nxt, cost, q, a) for name, nxt, cost, q, a in records}
    assert len(indexed) == len({item[:3] for item in indexed.values()}) == 8
    forward = indexed["spine first"]
    reverse = indexed["twigs first"]
    assert forward[:2] == reverse[:2] and forward[2] != reverse[2]
    assert forward[2][::-1] == reverse[2] and forward[3][::-1] == reverse[3]
    assert max(k for _, k in indexed["cheap repeats"][2]) <= 3
    _, _, q, a = indexed["one signed loop"]
    assert (0, 10**15) in q and a == tuple((0, -1000000 * k) for _, k in q)

    _, cost, q, a = indexed["marked ring entry"]
    replies = dict(zip(q, a))
    tail = 4097
    assert replies[0, tail - 1] == (tail - 1, sum(cost[:tail - 1]))
    assert replies[0, tail] == (tail, sum(cost[:tail]))
    assert replies[0, tail + 19] == (tail, sum(cost))
    assert sum(indexed["zero net rotation"][1]) == 0
    print("Verified eight cases by reversed doubling and bounded replay")


if __name__ == "__main__":
    main()
