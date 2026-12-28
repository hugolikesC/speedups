"""Compare every response with a stable full sort of the updated catalog."""

from workload import cases, special


def _check_stream(initial, k, batches):
    before = (tuple(i for i in initial), tuple(tuple(pair for pair in b) for b in batches))
    scores = list(initial)
    ranker = special(initial, k)
    other_initial = tuple(-s for s in initial[::-1])
    other = special(other_initial, 1)
    shadow = list(other_initial)
    saved = []

    def check(instance, current, batch, count):
        for title, score in batch:
            current[title] = score
        expected = tuple(sorted(range(len(current)), key=lambda i: -current[i])[:count])
        result = instance.apply(batch)
        assert type(result) is tuple and all(type(i) is int for i in result)
        assert result == expected
        saved.append((result, expected))

    for batch in batches:
        check(ranker, scores, batch, k)
        check(other, shadow, tuple((i, -s) for i, s in batch[::-1]), 1)
    del ranker, other
    assert before == (initial, batches)
    assert all(result == expected for result, expected in saved)


def _edges():
    n = 256
    low, high = -(10**12), 10**12
    tied = (0,) * n
    # Promote a tied group, then drop it below all the unseen titles.
    batches = (
        (), ((255, 0),), tuple((i, high) for i in range(255, 207, -1)),
        ((0, high), (7, high), (1, low)),
        tuple((i, low) for i in range(208, 256)) + ((0, low), (7, low)),
        (), tuple((i, i - 128) for i in range(n)),
        tuple((i, high) for i in reversed(range(n))), (),
    )
    for k in (1, 4, 47, 127, 128, n - 1, n):
        _check_stream(tied, k, batches)
    # Ties spanning the reserve boundary, no-op updates and repeated trims.
    initial = tuple((i % 9) - 4 for i in range(n))
    mixed = tuple(tuple(((j * 13 + t * 11) % n, ((j + 3 * t) % 7) - 3)
                        for j in range((t * 37) % (n + 1)))
                  for t in range(50))
    for k in (1, 3, 17, 79, 101, n):
        _check_stream(initial, k, mixed)
    _check_stream((low,), 1, ((), ((0, high),), (), ((0, low),)))


def _validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(x) is int and abs(x) <= 10**12 for x in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000 and () in batches
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, value = pair
            assert type(i) is int and 0 <= i < n
            assert type(value) is int and abs(value) <= 10**12


def main():
    _edges()
    earlier = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        name, = data
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(ch.isalnum() or ch in " -" for ch in name)
        payload = data[name]
        _validate(payload)
        if earlier is not None:
            assert earlier[0] == name and earlier[1] != payload
        _check_stream(*payload)
        initial, k, batches = payload
        print(seed, len(initial), "titles,", k, "places,", len(batches),
              "reports,", sum(map(len, batches)), "replacements")
        earlier = name, payload
    print("All checks passed.")


if __name__ == "__main__":
    main()
