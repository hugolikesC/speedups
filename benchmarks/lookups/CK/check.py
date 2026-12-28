"""Standalone correctness checks for the station workload and range minima."""

import random

from workload import cases, special


def _scan(spec, request):
    result = []
    for left, right in request:
        if left == right:
            result.append((None, None))
            continue
        first = left
        for i in range(left + 1, right):
            if spec[i] < spec[first]:
                first = i
        result.append((spec[first], first))
    return tuple(result)


def _compare(engine, spec, request):
    expected = _scan(spec, request)
    answer = engine.apply(request)
    assert type(answer) is tuple and answer == expected
    for pair in answer:
        assert type(pair) is tuple
        assert pair == (None, None) or all(type(x) is int for x in pair)
    return answer, expected


def _toys():
    arrays = [
        (0,),
        (7,) * 17,
        (4, 1, 1, 3, 1, 0),
        (10**9, -10**9, -10**9, 10**9, -10**9),
        tuple(range(65)),
        tuple(range(64, -1, -1)),
        (1, 0) * 33,
        (3, -4, -4, 2, 1, -5, 0, -5, -5) * 5,
    ]
    for spec in arrays:
        engine = special(spec)
        n = len(spec)
        _compare(engine, spec, ())
        for left in range(n + 1):
            batch = tuple((left, r) for r in range(left, n + 1))
            _compare(engine, spec, batch[::-1] + batch)


def _generated(seed):
    sample = cases(seed)
    assert list(sample) == ["rolling-weather-lows"]
    assert cases(seed) == sample
    spec, requests = sample["rolling-weather-lows"]
    n = len(spec)
    assert type(spec) is tuple and 1024 <= n <= 16384
    assert all(type(x) is int and abs(x) <= 10**9 for x in spec)
    assert type(requests) is list and 64 <= len(requests) <= 100
    engine = special(spec)
    reverse = spec[::-1]
    other = special(reverse)
    saved = []
    length = 0
    empty = tied = duplicate = False
    for request in requests:
        assert type(request) is tuple and len(request) <= 80
        duplicate |= len(set(request)) < len(request)
        for pair in request:
            assert type(pair) is tuple
            left, right = pair
            assert type(left) is int and type(right) is int
            assert 0 <= left <= right <= n
            length += right - left
            empty |= left == right
        answer, baseline = _compare(engine, spec, request)
        saved.append((answer, baseline))
        if not tied:
            for (left, right), (value, _) in zip(request, baseline):
                if left < right and spec[left:right].count(value) > 1:
                    tied = True
                    break
        _compare(other, reverse, request[::-1])
    assert 100_000 <= length <= 5_000_000
    assert empty and tied and duplicate and () in requests

    rng = random.Random(seed)
    for _ in range(8):
        batch = [(0, n), (n, n), (n - 1, n), (0, 0), (0, n)]
        for _ in range(64):
            a = int(rng.random() * (n + 1))
            b = int(rng.random() * (n + 1))
            batch.append((min(a, b), max(a, b)))
        _compare(other, reverse, tuple(batch))
        _compare(engine, spec, tuple(reversed(batch)))
    _compare(engine, spec, requests[0])
    del engine, other
    assert all(answer == expected for answer, expected in saved)
    return spec, tuple(map(len, requests))


def main():
    _toys()
    first, shape1 = _generated(1)
    second, shape2 = _generated(2)
    assert first != second and shape1 != shape2
    print("Weather checks passed.")


if __name__ == "__main__":
    main()
