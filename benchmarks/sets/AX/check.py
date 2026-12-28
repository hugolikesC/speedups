"""Deterministic differential checks for the store queue."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def _reference(scores, k):
    return tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])


def _replay(spec, requests, generated=False):
    initial, k = spec
    scores = list(initial)
    engine = special(spec)
    saved = []
    changed = False
    for request in requests:
        if generated:
            assert type(request) is tuple
            assert all(type(pair) is tuple and len(pair) == 2 for pair in request)
            assert len(dict(request)) == len(request)
        for i, value in request:
            if generated:
                assert type(i) is int and 0 <= i < len(scores)
                assert type(value) is int and 0 <= value <= 4
            changed |= scores[i] != value
            scores[i] = value
        want = _reference(scores, k)
        got = engine.apply(request)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == want
        saved.append((got, want))
        if generated:
            assert scores[want[-1]] == 3 and scores.count(3) >= 256
    del engine
    assert all(got == want for got, want in saved)
    if generated:
        assert changed


def _samples():
    shapes = []
    for seed in (1, 2):
        data = cases(seed)
        assert data == cases(seed) and list(data) == ["store-stockouts"]
        spec, requests = data["store-stockouts"]
        initial, k = spec
        assert type(initial) is tuple and 2048 <= len(initial) <= 12288
        assert all(type(v) is int and 0 <= v <= 4 for v in initial)
        assert k == 64 and type(requests) is list and 64 <= len(requests) <= 100
        assert () in requests and sum(map(len, requests)) <= 160_000
        shapes.append((len(initial), tuple(map(len, requests))))
        _replay(spec, requests, generated=True)
    assert shapes[0][0] != shapes[1][0] and shapes[0][1] != shapes[1][1]


def _edges():
    h = _LIMIT
    initial = (0, 3, 3, 4, 3, 1, 2)
    batches = [
        (), ((5, 3), (4, 0)), ((0, 3),), ((3, 3), (0, 1)),
        ((1, 0), (2, 0)), ((5, 0), (4, 2), (2, 2)),
        ((6, h), (0, h), (2, 4), (4, 5)), ((0, 5), (4, h)),
    ]
    for v in (3, -h, h):
        batches.append(tuple((i, v) for i in reversed(range(len(initial)))))
        batches.extend([((0, v),), ()])
    for k in (1, 3, len(initial)):
        _replay((initial, k), batches)
    _replay(((3,), 1), [(), ((0, -h),), ((0, h),), ((0, 3),)])

    left, right = special((initial, 3)), special((initial, 3))
    first = left.apply(())
    assert right.apply(((0, h),)) == (0, 3, 1)
    assert left.apply(((3, 0),)) == (1, 2, 4)
    assert right.apply(()) == (0, 3, 1)
    del left, right
    assert first == (3, 1, 2)


def _stress():
    # Rotate between all three cutoff regimes, with shuffled partial batches.
    n = 149
    for seed in (1, 2):
        rng = Random(seed)
        requests = []
        for turn in range(120):
            base = (3, -_LIMIT, _LIMIT)[(turn // 10) % 3]
            if turn % 10 == 0:
                requests.append(tuple((i, base) for i in reversed(range(n))))
            else:
                ids = rng.sample(range(n), rng.randrange(n + 1))
                values = (-_LIMIT, -1, 0, 2, 3, 3, 4, 5, _LIMIT)
                requests.append(tuple((i, rng.choice(values)) for i in ids))
        _replay(((3,) * n, 64), requests)


def main():
    _edges()
    _stress()
    _samples()
    print("store-stockouts checks passed")


if __name__ == "__main__":
    main()
