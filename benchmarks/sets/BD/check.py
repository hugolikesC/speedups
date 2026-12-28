"""Standalone correctness checks for warehouse-movers."""

from random import Random

from workload import cases, special


def compare(*streams):
    engines = [special(spec) for spec, _ in streams]
    tables = [list(spec[0]) for spec, _ in streams]
    saved = []
    for step in range(max(len(requests) for _, requests in streams)):
        for j, ((_, k), requests) in enumerate(streams):
            if step >= len(requests):
                continue
            batch = requests[step]
            scores = tables[j]
            for i, new in batch:
                scores[i] = new
            ranks = sorted((-value, i) for i, value in enumerate(scores))
            expected = tuple(i for _, i in ranks[:k])
            actual = engines[j].apply(batch)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected, (j, step, actual, expected)
            saved.append((actual, expected))
    del engines
    assert all(actual == expected for actual, expected in saved)


def sample(seed):
    data = cases(seed)
    assert data == cases(seed)
    assert type(data) is dict and list(data) == ["warehouse-movers"]
    spec, requests = data["warehouse-movers"]
    initial, k = spec
    n = len(initial)
    assert type(spec) is tuple and type(initial) is tuple
    assert 2048 <= n <= 12288 and type(k) is int and 1 <= k <= min(n, 1024)
    assert all(type(v) is int and abs(v) <= 10**12 for v in initial)
    assert len(set(sorted(initial)[-k:])) < k
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert () in requests and sum(map(len, requests)) <= 160_000
    counts = list(initial)
    rises = drops = 0
    for batch in requests:
        assert type(batch) is tuple and len(dict(batch)) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, v = pair
            assert type(i) is int and 0 <= i < n
            assert type(v) is int and abs(v) <= 10**12
            rises += v > counts[i]
            drops += v < counts[i]
            counts[i] = v
    assert rises and drops
    return spec, requests


def boundaries():
    # Five retained IDs initially. Ties cross the reserve and winner cutoffs.
    spec = ((10, 10, 10, 9, 9, 8, 8, 8, 8), 3)
    shrink = [
        (), ((5, 9), (6, 9)), ((4, -1), (3, -1)), ((2, -1),),
        ((0, 9), (8, 9)), ((7, 11), (5, 11)), (), (),
    ]
    grow = [
        ((5, 11),), ((6, 11),), ((6, 11),), ((5, 0), (6, 0)),
        tuple((i, -10**12) for i in reversed(range(9))), ((8, 10**12),),
    ]
    compare((spec, shrink), (spec, grow))

    swap = ((0, 8), (3, 10))
    spec = ((10, 9, 8, 7), 2)
    compare((spec, [swap, (), ((3, 0),)]),
            (spec, [swap[::-1], (), ((3, 0),)]))

    # Place the high scores off the sampling stride, then invert the order.
    for n in (19, 20, 21):
        start = tuple(-5 if i % 4 == 0 else 5 for i in range(n))
        compare(((start, 3), [(), tuple((i, -v) for i, v in enumerate(start))]))


def stress(seed):
    rng = Random(seed)
    values = (-10**12, -2, -1, 0, 0, 0, 1, 2, 10**12)
    for n in (1, 2, 7, 8, 23, 128):
        initial = (0,) * n
        batches = []
        for step in range(64):
            density = (0, 0.05, 0.25, 1)[step % 4]
            batches.append(tuple(
                (i, values[int(rng.random() * len(values))])
                for i in reversed(range(n)) if rng.random() < density
            ))
        for k in sorted({1, min(3, n), (n + 1) // 2, n}):
            compare(((initial, k), batches))


def main():
    boundaries()
    one, two = sample(1), sample(2)
    assert one[0] != two[0] and list(map(len, one[1])) != list(map(len, two[1]))
    compare(one, two)
    stress(1)
    stress(2)
    print("warehouse-movers checks passed")


if __name__ == "__main__":
    main()
