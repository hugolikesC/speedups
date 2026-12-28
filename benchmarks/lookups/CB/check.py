"""Standalone differential checks for engine.py."""

from random import Random

from engine import _BLOCK, make


def oracle(values, left, right):
    if left == right:
        return None, None
    winner = left
    for i in range(left + 1, right):
        if values[i] < values[winner]:
            winner = i
    return values[winner], winner


def check(index, values, request):
    expected = tuple(oracle(values, left, right) for left, right in request)
    actual = index.apply(request)
    assert type(actual) is tuple and actual == expected, (request, actual, expected)
    for pair in actual:
        assert type(pair) is tuple
        assert pair[1] is None or type(pair[1]) is int
    return actual, expected


def boundaries():
    b = _BLOCK
    widths = (0, 1, 2, b - 1, b, b + 1, 2*b, 4*b, 8*b)
    for n in (1, b - 1, b, b + 1, 2*b - 1, 2*b, 2*b + 1, 9*b + 3):
        for values in ((7,) * n, tuple(range(n)), tuple(reversed(range(n)))):
            index = make(values)
            check(index, values, ())
            check(index, values, ((n, n), (0, n), (0, 0), (n - 1, n), (0, n)))
            for left in range(n):
                request = tuple((left, min(n, left + w)) for w in widths)
                check(index, values, request)

    # Force both split orders, with ties in the clipped edges and interior.
    n = 5*b + 4
    for outer in ((-10**9, -9), (-9, -10**9), (-8, -8)):
        data = [10**9] * n
        data[0], data[-1] = outer
        for i in (b - 1, 2*b, 3*b + 1, n - 2):
            data[i] = -8
        values = tuple(data)
        request = ((1, n - 1), (b, n - 1), (b + 1, 5*b), (1, n),
                   (0, n - 1), (2*b + 1, n - 1), (1, n - 1))
        check(make(values), values, request)


def differential(seed):
    rng = Random(seed)
    n = 65 * _BLOCK - 3
    x = tuple(int(rng.random() * 15) - 7 for _ in range(n))
    y = tuple(int(rng.random() * 10**9) for _ in range(n))
    a, b = make(x), make(y)
    saved = []
    for turn in range(64):
        batch = []
        for _ in range(32):
            left = int(rng.random() * (n + 1))
            limit = min(n - left, _BLOCK + 2) if turn % 2 else n - left
            batch.append((left, left + int(rng.random() * (limit + 1))))
        request = tuple(batch) + (batch[0], (0, n), (n, n))
        old = check(a, x, request)
        other = check(b, y, request)
        if turn == 0:
            saved.extend((old, other))
            first = request
    check(a, x, first)
    check(b, y, first)
    del a, b
    for reply, expected in saved:
        assert reply == expected


if __name__ == "__main__":
    boundaries()
    for test_seed in (1, 2):
        differential(test_seed)
    print("All checks passed.")
