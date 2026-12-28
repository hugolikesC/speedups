"""Differential checks for the latency reports."""

import random

from workload import cases, special


def reference(spec, request):
    return tuple(
        min(((spec[i], i) for i in range(left, right)), default=(None, None))
        for left, right in request
    )


def exercise(a, b, requests):
    engines = special(a), special(b)
    saved = []
    for request in requests:
        for engine, spec in zip(engines, (a, b)):
            expected = reference(spec, request)
            reply = engine.apply(request)
            assert type(reply) is tuple and reply == expected
            for pair in reply:
                assert type(pair) is tuple
                assert pair == (None, None) or all(type(x) is int for x in pair)
            saved.append((reply, expected))
    del engine, engines
    assert all(reply == expected for reply, expected in saved)


def check_sample(seed):
    sample = cases(seed)
    assert sample == cases(seed) and list(sample) == ["sparse-latency-floors"]
    spec, requests = sample["sparse-latency-floors"]
    n = len(spec)
    assert type(spec) is tuple and 14336 <= n <= 16384
    assert all(type(t) is int and 1 <= t <= 31 for t in spec)
    assert type(requests) is list and len(requests) == 96 and requests.count(()) == 80
    assert all(type(q) is tuple and len(q) <= 3 for q in requests)
    windows = [pair for q in requests for pair in q]
    for pair in windows:
        left, right = pair
        assert type(pair) is tuple and type(left) is type(right) is int
        assert 0 <= left <= right <= n
    assert 100_000 <= sum(r - l for l, r in windows) <= 5_000_000
    assert (0, n) in windows and spec[0] == spec[-1] == 1
    assert (n, n) in windows and any(l < r and min(spec[l:r]) > 1 for l, r in windows)

    rng = random.Random(seed)
    stress = []
    for _ in range(80):
        x = int(rng.random() * (n + 1))
        y = int(rng.random() * (n + 1))
        stress.append((min(x, y), max(x, y)))
    extra = [tuple(stress), (), tuple(reversed(stress)), requests[0]]
    exercise(spec, (10**9,) * n, requests + extra)
    return spec, tuple(map(len, requests))


def main():
    exercise((1,), (5,), [(), ((0, 0), (1, 1)), ((0, 1),) * 80, ()])
    # Minima just outside the window, ties inside, and a hit at the last position.
    q = ((1, 5), (2, 6), (0, 6), (1, 5), (3, 3), (6, 6), (4, 5))
    exercise((1, 9, 4, 4, 7, 1), (8, 2, 1, 1, 2, 8), [q, (), q[::-1], q])
    a, shape_a = check_sample(1)
    b, shape_b = check_sample(2)
    assert a != b and shape_a != shape_b
    print("Latency checks passed.")


if __name__ == "__main__":
    main()
