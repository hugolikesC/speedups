"""Meter itinerary checks with an independent elapsed-time calculation."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def itinerary(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        path = [start]
        while len(path) <= steps:
            path.append(nxt[path[-1]])
        elapsed = sum(60 + cost[meter] for meter in path[:-1])
        answers.append((path[-1], elapsed - 60 * steps))
    return tuple(answers)


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    assert all(type(t) is tuple for t in data)
    nxt, cost, queries = data
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and -60 < c <= 1000000 for c in cost)
    if m:
        assert queries[0][1] == horizon
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    return nxt, cost, tuple(pair[0] for pair in queries)


def check_answers(data):
    actual = direct(*data)
    assert type(actual) is tuple and len(actual) == len(data[2])
    for answer in actual:
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(v) is int for v in answer)
    assert actual == itinerary(*data)
    return actual


def hand_example():
    # Stops 0 and 4 lead into 1 -> 2 -> 3 -> 1, with +3 s per round.
    # Starting at 4, five visits add -12 + 18 - 5 - 10 + 18 = 9.
    data = (
        (1, 2, 3, 1, 2, 5),
        (30, -10, 18, -5, -12, 7),
        ((0, 0), (0, 4), (4, 5), (3, 2), (2, 1), (1, 3), (5, 3), (0, 4)),
    )
    expected = ((0, 0), (1, 33), (3, 9), (2, -15), (3, 18), (1, 3), (5, 21), (1, 33))
    assert check_answers(data) == expected


def main():
    hand_example()
    checked = 0
    seeds = (None, 1, 2, 7, 17, 1107, -4869, 2**33 + 57)
    for index, seed in enumerate(seeds):
        m = 1 + 2 * index
        for n in (1, 2, 9, 24, 43, 151, 347):
            zero = generate(seed, n, 0, 13)
            validate(zero, n, 0, 13)
            assert check_answers(zero) == ()
            baseline = None
            for horizon in (0, 1, 2, 9, 63, 357):
                data = generate(seed, n, m, horizon)
                signature = validate(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                assert data[:2] == zero[:2]
                if baseline is None:
                    baseline = signature
                assert signature == baseline
                check_answers(data)
                checked += 1
    assert checked == 336

    n, m = 1173, 47
    base = generate(53, n, m, 29)
    signature = validate(base, n, m, 29)
    other = validate(generate(54, n, m, 29), n, m, 29)
    assert all(a != b for a, b in zip(signature, other))
    nxt, cost, starts = signature
    incoming = [0] * n
    for successor in nxt:
        incoming[successor] += 1
    assert min(incoming) == 0 and max(incoming) > 1
    assert min(cost) < 0 < max(cost)
    assert len(set(starts)) > 1

    # No execution of long walks.
    for horizon in (10**12 + 13, 10**15 - 1, 10**15):
        large = generate(53, n, m, horizon)
        assert validate(large, n, m, horizon) == signature
        assert large == generate(53, n, m, horizon)
        assert len({steps for _, steps in large[2]}) > 1


if __name__ == "__main__":
    main()
