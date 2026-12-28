"""Differential checks for the camera preview workload."""

from random import Random

from workload import cases, special


def _check(spec, requests):
    initial, k = spec
    scores = list(initial)
    engine = special(spec)
    saved = []
    for batch in requests:
        for i, score in batch:
            scores[i] = score
        ranked = sorted((-score, i) for i, score in enumerate(scores))
        expected = tuple(i for _, i in ranked[:k])
        actual = engine.apply(batch)
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == expected
        saved.append((actual, expected))
    del engine
    assert all(actual == expected for actual, expected in saved)


def _toys():
    low, high = -(10**12), 10**12
    _check(((low,), 1), [(), ((0, high),), ((0, high),), ()])
    initial = (3, 3, 3, 3, 3, 3, 3, 3)
    batches = [
        (), (),
        ((7, 3), (0, 3)),
        tuple((i, high - i // 2) for i in reversed(range(8))),
        ((6, low), (7, low)),
        tuple((i, low + 100 * i) for i in range(8)),
        ((7, low), (6, low), (5, low), (0, high)),
        tuple((i, low) for i in reversed(range(8))),
        (),
    ]
    for k in (1, 3, 6, 7, 8):
        _check((initial, k), batches)

    a = special((initial, 6))
    b = special((initial, 6))
    first = a.apply(((7, high),))
    assert b.apply(()) == (0, 1, 2, 3, 4, 5)
    assert b.apply(((0, low),)) == (1, 2, 3, 4, 5, 6)
    assert a.apply(((6, high),)) == (6, 7, 0, 1, 2, 3)
    del a, b
    assert first == (7, 0, 1, 2, 3, 4)


def _stress(n, seed):
    draw = Random(seed).random
    for step in range(24):
        stride = (1, 2, 5, 37)[step % 4]
        width = (1, 4, 15, 10**12)[step // 4 % 4]
        yield tuple((i, int(2 * width * draw()) - width)
                    for i in range(n - 1, -1, -stride))
        yield ()


def _sample(seed):
    sample = cases(seed)
    assert list(sample) == ["camera-frames"] and sample == cases(seed)
    spec, requests = sample["camera-frames"]
    initial, k = spec
    n = len(initial)
    assert type(initial) is tuple and n == 48 * 64 and k == 6
    assert all(type(s) is int and 0 <= s <= 100 for s in initial)
    assert type(requests) is list and len(requests) == 72
    sizes = tuple(map(len, requests))
    for start in range(0, 72, 18):
        group = sizes[start:start + 18]
        assert group.count(0) == group.count(n) == 1
    assert sum(sizes) <= 160_000
    state = list(initial)
    cutoff_tie = False
    for batch in requests:
        assert type(batch) is tuple
        assert all(type(pair) is tuple for pair in batch)
        assert len({i for i, _ in batch}) == len(batch)
        assert all(type(i) is int and 0 <= i < n and type(s) is int
                   and 0 <= s <= 100 for i, s in batch)
        if batch:
            assert len(batch) == n or 20 * 64 <= len(batch) <= 30 * 64
            assert len({i // 64 for i, _ in batch}) * 64 == len(batch)
            assert sum(state[i] != s for i, s in batch) > n // 3
            for i, s in batch:
                state[i] = s
            grades = sorted(state, reverse=True)
            cutoff_tie |= grades[k - 1] == grades[k]
    assert cutoff_tie
    _check(spec, requests)
    _check(spec, _stress(n, seed))
    return initial, sizes


def main():
    _toys()
    first, shape = _sample(1)
    second, other_shape = _sample(2)
    assert first != second and shape != other_shape
    print("Camera frame checks passed.")


if __name__ == "__main__":
    main()
