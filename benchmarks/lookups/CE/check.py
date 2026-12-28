"""Differential and lifetime checks for engine.py."""

from random import Random

from engine import make


def _scan(spec, left, right):
    if left == right:
        return None, None
    at = left
    for i in range(left + 1, right):
        if spec[i] < spec[at]:
            at = i
    return spec[at], at


def _check(tree, spec, request):
    expected = tuple(_scan(spec, *interval) for interval in request)
    result = tree.apply(request)
    assert type(result) is tuple and result == expected
    for pair in result:
        assert type(pair) is tuple
        if pair[0] is not None:
            assert type(pair[0]) is int and type(pair[1]) is int
    return result, expected


def _boundaries():
    for n in (1, 15, 16, 17, 31, 32, 33, 47, 48, 49, 65):
        spec = tuple(i % 7 - 3 for i in range(n))
        tree = make(spec)
        _check(tree, spec, ())
        for left in range(n + 1):
            request = tuple((left, r) for r in range(n, left - 1, -1))
            _check(tree, spec, request)

    # The 33rd complete block or superblock requires another tree level.
    edges = (0, 1, 15, 16, 17, 255, 256, 257)
    for n in (255, 256, 257, 527, 528, 529, 4095, 4096, 4097, 8447, 8448, 8449):
        spec = tuple(range(n, 0, -1))
        request = tuple((i, n - j) for i in edges for j in edges if i + j <= n)
        _check(make(spec), spec, request)


def _ties_and_lifetime():
    n = 16384
    lows = (1, 16, 256, 4096, 8192, 12288, 16128, 16368, 16382)
    a = tuple(-10**9 if i in lows else 10**9 for i in range(n))
    b = (10**9,) * n
    first, second = make(a), make(b)
    # Exclude each tied minimum in turn, across both fringes and the middle.
    request = ((0, n), (n, n), (0, n), (1, n - 1))
    request += tuple((i + 1, n - 1) for i in lows)
    request += tuple((0, i) for i in lows)
    saved = []
    for batch in (request, request[::-1], (), request):
        saved.append(_check(first, a, batch))
        saved.append(_check(second, b, batch))
    del first, second, a, b
    for result, expected in saved:
        assert result == expected


def _random_checks(seed):
    rng = Random(seed)
    for n in (1024, 8448, 16383):
        spec = tuple(int(rng.random() * 101) - 50 for _ in range(n))
        tree = make(spec)
        for _ in range(4):
            request = []
            for _ in range(48):
                left = int(rng.random() * (n + 1))
                right = left + int(rng.random() * (n - left + 1))
                request.append((left, right))
            _check(tree, spec, tuple(request))


if __name__ == "__main__":
    _boundaries()
    _ties_and_lifetime()
    for seed in (1, 2):
        _random_checks(seed)
    print("All checks passed.")
