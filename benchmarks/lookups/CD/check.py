"""Differential checks for the online range minimum engine."""

import random

from engine import make


def check(engine, spec, request):
    expected = tuple(
        min(((spec[i], i) for i in range(left, right)), default=(None, None))
        for left, right in request
    )
    answer = engine.apply(request)
    assert type(answer) is tuple and answer == expected, (request, answer, expected)
    for pair in answer:
        assert type(pair) is tuple
        if pair[1] is not None:
            assert type(pair[0]) is int and type(pair[1]) is int
    return answer, expected


def boundaries():
    check(make((0,)), (0,), ((0, 0), (0, 1), (1, 1), (0, 1)))
    n = 513
    lows = (31, 32, 64, 127, 255, 256, 511, 512)
    tied = tuple(-10**9 if i in lows else 10**9 for i in range(n))
    for spec in (tied, (4,) * n, tuple(range(n)), tuple(reversed(range(n)))):
        engine = make(spec)
        check(engine, spec, ())
        for width in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 32, 1):
            request = tuple(
                (left, left + size)
                for size in (width - 1, width, width + 1)
                for left in (0, 1, 15, 31, 32, 63, 64, 127, 128, n - size)
                if left + size <= n
            )
            check(engine, spec, request + ((0, n), (n, n), (0, n)))


def transitions():
    # Two overlapping windows, a clipped final window, then the whole index.
    end = 7 * 2048
    spec = [i % 17 for i in range(end + 129)]
    spec[2016] = spec[2048] = -999999999
    spec[3038] = -10**9
    spec = tuple(spec)
    engine = make(spec)
    for start in (0, 2048):
        check(engine, spec, tuple((i, i + 2048) for i in range(start, start + 3)))
    check(engine, spec, ((end, end + 120), (end + 1, end + 121),
                         (end + 3, len(spec))))
    # Outward block winners fall outside the request on both sides.
    edges = ((2017, 3009), (2049, 3009), (2049, 3011))
    saved, expected = check(engine, spec, edges)
    check(engine, spec, ((26, 12345), (2017, 3010), (2050, 3009)))
    # Force exact-answer cache eviction and retry with the global table.
    for width in range(33, 81):
        check(engine, spec, tuple((i, i + width) for i in range(50)))
    check(engine, spec, edges)
    del engine
    assert saved == expected


def mixed(seed, n):
    rng = random.Random(seed)

    def below(limit):
        return int(rng.random() * limit)

    a = tuple(below(17) - 8 for _ in range(n))
    b = tuple(100 + below(10000) for _ in range(n))
    first, second = make(a), make(b)
    original = ((0, n), (n, n), (n - 1, n), (5, 10), (0, n))
    saved = [check(first, a, original), check(second, b, original)]
    for step in range(72):
        batch = []
        for j in range(32):
            width = below(9 if step < 8 or j % 3 == 0 else n + 1)
            left = below(n - width + 1)
            batch.append((left, left + width))
        request = tuple(batch + batch[:2])
        check(first, a, request)
        check(second, b, request)
        if step == 35:
            saved.append(check(first, a, request))
            check(first, a, request[::-1])
    check(first, a, original)
    check(second, b, ())
    del first, second
    for answer, expected in saved:
        assert answer == expected


if __name__ == "__main__":
    boundaries()
    transitions()
    mixed(1, 1024)
    mixed(2, 1031)
    print("Checks passed")
