"""Check every ordered result independently by doubling transition lengths."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def doubled(nxt, cost, queries):
    # At bit b we know each state's destination and charge after 2**b moves.
    states = [s for s, _ in queries]
    totals = [0] * len(queries)
    bits = max((k for _, k in queries), default=0).bit_length()
    for b in range(bits):
        for i, (_, k) in enumerate(queries):
            if k & (1 << b):
                old = states[i]
                totals[i] += cost[old]
                states[i] = nxt[old]
        if b + 1 < bits:
            cost = tuple(value + cost[target] for value, target in zip(cost, nxt))
            nxt = tuple(nxt[target] for target in nxt)
    return tuple(zip(states, totals))


def validate(item):
    assert type(item) is tuple and len(item) == 5
    label, nxt, cost, queries, expected = item
    assert type(label) is str and 0 < len(label) <= 32
    assert label.isascii() and label.isprintable()
    assert all(type(x) is tuple for x in item[1:])
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and abs(c) <= 1000000 for c in cost)
    assert len(queries) == len(expected) <= 64 and len(queries) % 2 == 0
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair) and 0 <= pair[0] < n
    assert all(0 <= k <= 10**15 for _, k in queries)
    assert doubled(nxt, cost, queries) == expected, label

    known = {}
    for request, answer in zip(queries, expected):
        assert known.setdefault(request, answer) == answer
        state, k = request
        if k <= 64:
            total = 0
            for _ in range(k):
                total += cost[state]
                state = nxt[state]
            assert answer == (state, total)


def check_layout(nxt, queries):
    # Odd positions are disconnected rings with no other incoming edges.
    incoming = Counter(nxt)
    private = set()
    for start, _ in queries[1::2]:
        node = start
        while True:
            assert node not in private and incoming[node] == 1
            private.add(node)
            node = nxt[node]
            if node == start:
                break
    stages = 0
    for start, _ in queries[::2]:
        node = start
        path = set()
        while node not in path:
            assert node not in private
            path.add(node)
            node = nxt[node]
        stages = max(stages, sum(incoming[x] >= 2 for x in path))
    assert stages >= 2


def main():
    examples = tuple(cases())
    assert len(examples) == len({case[0] for case in examples}) == 8
    assert len({case[1:4] for case in examples}) == 8
    assert any(max(k for _, k in item[3]) <= 2 for item in examples)
    assert any(k == 10**15 for item in examples for _, k in item[3])
    assert any(len(set(item[3])) < len(item[3]) for item in examples)
    for item in examples:
        validate(item)
        check_layout(item[1], item[3])

    by_name = {item[0]: item for item in examples}
    seam = by_name["three-step entry"]
    assert seam[4][:10:2] == ((6, 31), (7, 38), (8, 68), (9, 56), (7, 35))
    tree = by_name["binary intake"]
    for (s, k), answer in zip(tree[3][::2], tree[4][::2]):
        levels = (s + 1).bit_length() - 1
        end = ((s + 1) >> min(k, levels)) - 1
        assert answer == (end, -900000*k + 3*(s - end))
    count = sum(len(item[3]) for item in examples)
    print("Verified eight cases with", count, "ordered results.")


if __name__ == "__main__":
    main()
