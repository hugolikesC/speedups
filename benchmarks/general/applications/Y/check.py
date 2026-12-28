"""Check every ordered reply against stable full sorting."""

from random import Random

from workload import cases, special


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(s) is int and abs(s) <= 10**12 for s in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert sum(map(len, batches)) <= 60000
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(score) is int and abs(score) <= 10**12
            seen.add(i)


def check(payload):
    validate(payload)
    initial, k, batches = payload
    first, second = special(initial, k), special(initial, k)
    a, b = list(initial), list(initial)
    saved = []

    def compare(instance, scores, batch):
        for i, replacement in batch:
            scores[i] = replacement
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        expected = tuple(order[:k])
        actual = instance.apply(batch)
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == expected
        saved.append((actual, expected))

    # Identical starting data, independent histories, opposite arrival orders.
    for forward, backward in zip(batches, reversed(batches)):
        compare(first, a, forward)
        compare(second, b, backward[::-1])
    compare(first, a, ())
    compare(second, b, ())
    del first, second
    assert all(old == expected for old, expected in saved)


def edge_cases(seed):
    draw = Random(seed).random
    # Non-power-of-two size, score ties and batches straddling the bulk cutoff.
    n = 257
    scores = (-10**12, -1, 0, 0, 1, 10**12)
    initial = tuple(scores[int(draw() * len(scores))] for _ in range(n))
    batches = []
    for width in (0, 1, 4, 51, 52, 7, 36, 0, 64, n, 3, 1, 0, 21):
        start = int(draw() * n)
        batches.append(tuple(((start + 17 * j) % n, scores[int(draw() * len(scores))])
                             for j in range(width)))
    for k in (1, 9, 74, 256, 257):
        yield initial, k, tuple(batches)


def main():
    first_name = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (name, payload), = data.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        if first_name is None:
            first_name, first_payload = name, payload
        else:
            assert name == first_name and payload != first_payload
        check(payload)
        assert cases(seed) == data
        initial, k, batches = payload
        print(seed, len(initial), "products", k, "places", len(batches),
              "polls", sum(map(len, batches)), "updates")
        for test in edge_cases(seed):
            check(test)

    # Drain the reserve with small demotions, then improve many tied outsiders.
    check(((0,) * 256, 5, (
        (), tuple((i, -1) for i in range(7)),
        tuple((i, -2) for i in range(7, 14)), (),
        tuple((i, 1) for i in range(220, 256)),
        ((223, -1), (4, 1), (0, 1)), ((0, 1),), (),
    )))
    check(((0,) * 8192, 8192, (
        ((8191, 10**12),), (), ((0, -10**12),), ((0, 0), (8191, 0)),
    )))
    check(((10**12,) * 256, 1, ((), (), (), ())))
    print("passed ordered comparisons, interleaved instances and retained replies")


if __name__ == "__main__":
    main()
