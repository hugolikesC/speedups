"""Check marker routing, elapsed time and reproducible workload generation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(seq) is tuple for seq in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(c) is int and 875 <= 1000 + c <= 1455 for c in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon

    # Every full circuit has two launch heads and two merges.
    incoming = [0] * n
    for target in nxt:
        incoming[target] += 1
    assert max(incoming) <= 2
    assert incoming.count(0) == incoming.count(2)
    if n < 10:
        assert incoming.count(1) == n
    else:
        assert incoming.count(0) >= 2 and incoming.count(0) % 2 == 0
    if n >= 137:
        assert incoming.count(0) >= 4


def reference(nxt, cost, queries):
    # Reconstruct the whole short trace, then subtract scheduled time
    # from the measured duration of all its traversed sections.
    answers = []
    for start, steps in queries:
        trace = [start]
        while len(trace) <= steps:
            trace.append(nxt[trace[-1]])
        elapsed = sum(1000 + cost[x] for x in trace[:-1])
        answers.append((trace[-1], elapsed - steps * 1000))
    return tuple(answers)


def hand_check():
    # The launch takes 980 + 1060 ms. One further lap adds 3140 ms.
    nxt = (1, 2, 0, 0, 3)
    cost = (-40, 210, -30, 60, -20)
    requests = ((4, 0), (4, 1), (4, 2), (4, 3), (4, 5), (1, 4), (2, 2), (4, 5))
    expected = ((4, 0), (3, -20), (0, 40), (1, 0), (0, 180), (2, 350), (1, -70), (0, 180))
    assert direct(nxt, cost, requests) == reference(nxt, cost, requests) == expected


def check(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    validate(data, n, m, horizon)
    assert data == generate(seed, n, m, horizon)
    answers = direct(*data)
    assert type(answers) is tuple and answers == reference(*data)
    for pair in answers:
        assert type(pair) is tuple and all(type(v) is int for v in pair)

    long_data = generate(seed, n, m, 10**15)
    validate(long_data, n, m, 10**15)
    assert long_data[:2] == data[:2]
    assert all(a[0] == b[0] for a, b in zip(data[2], long_data[2]))


def main():
    hand_check()
    sizes = (1, 2, 9, 10, 11, 12, 19, 36, 126, 137, 255, 381)
    horizons = (0, 1, 2, 7, 18, 35, 72, 97)
    for i, n in enumerate(sizes):
        for j in range(20):
            check(997 * i + j - 7, n, j, horizons[(i + j) % len(horizons)])

    a = generate(9, 2048, 320, 10**15)
    b = generate(10, 2048, 320, 10**15)
    for data in (a, b):
        validate(data, 2048, 320, 10**15)
        assert min(data[1]) < 0 < max(data[1])
        assert any(k != 10**15 for _, k in data[2])
    assert a[0] != b[0] and a[1] != b[1]
    assert any(x[0] != y[0] for x, y in zip(a[2], b[2]))
    print("Checked a hand trace, 240 small batches and horizon-independent generation.")


if __name__ == "__main__":
    main()
