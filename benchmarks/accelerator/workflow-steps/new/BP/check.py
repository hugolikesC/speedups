"""Validate the map, the request stream and the label accounting."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_batch(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    assert all(type(part) is tuple for part in data)
    nxt, cost, queries = data
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and 1 <= x <= 13 for x in cost)
    starts = []
    for index, query in enumerate(queries):
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is type(steps) is int
        assert 0 <= start < n and horizon // 2 <= steps <= horizon
        if index == 0:
            assert steps == horizon
        starts.append(start)
    return nxt, cost, tuple(starts)


def manifest(nxt, cost, queries):
    # Collect the visited bin IDs first. Each bin incurs one location
    # scan in addition to the individual stock labels stored there.
    answers = []
    for start, steps in queries:
        assert steps <= 512
        trail = [start]
        while len(trail) <= steps:
            trail.append(nxt[trail[-1]])
        stock_labels = sum(cost[bin_id] - 1 for bin_id in trail[:-1])
        answers.append((trail[-1], steps + stock_labels))
    return tuple(answers)


def compare(data):
    actual = direct(*data)
    assert type(actual) is tuple and len(actual) == len(data[2])
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair)
    assert actual == manifest(*data)
    return actual


def example():
    # Bin 2 descends through 1 to the circuit 0, 3, 5. Five checks
    # read 3 + 2 + 4 + 5 + 2 labels, leaving bin 0 to check next.
    data = (
        (3, 0, 1, 5, 3, 0, 6),
        (4, 2, 3, 5, 1, 2, 1),
        ((2, 5), (4, 4), (3, 3), (6, 4), (2, 0), (0, 1), (2, 5)),
    )
    assert compare(data) == ((0, 16), (3, 12), (3, 11), (6, 4),
                             (2, 0), (3, 4), (0, 16))


def main():
    example()
    checked = 0
    for seed in (None, -41, 1, 8, 107, 329, 2**40 + 11):
        for n, m in ((1, 7), (2, 1), (6, 11), (18, 5), (53, 9), (301, 13)):
            empty = generate(seed, n, 0, 51)
            inspect_batch(empty, n, 0, 51)
            assert compare(empty) == ()
            baseline = None
            for horizon in (0, 1, 3, 10, 49, 271):
                data = generate(seed, n, m, horizon)
                signature = inspect_batch(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                assert data[:2] == empty[:2]
                if baseline is None:
                    baseline = signature
                assert signature == baseline
                compare(data)
                checked += 1
    assert checked == 252

    # Only generate and inspect the large-horizon requests.
    n, m = 1800, 63
    baseline = inspect_batch(generate(319, n, m, 0), n, m, 0)
    changed = inspect_batch(generate(320, n, m, 0), n, m, 0)
    assert all(a != b for a, b in zip(baseline, changed))
    nxt, cost, starts = baseline
    assert len(set(starts)) > 1 and len(set(cost)) > 4
    assert any(x > i + 1 for i, x in enumerate(nxt))
    assert any(x < i - 1 for i, x in enumerate(nxt))
    assert len(set(nxt)) < n
    for horizon in (10**12, 10**15 - 1, 10**15):
        data = generate(319, n, m, horizon)
        assert inspect_batch(data, n, m, horizon) == baseline
        assert data == generate(319, n, m, horizon)
        assert len({steps for _, steps in data[2]}) > 1


if __name__ == "__main__":
    main()
