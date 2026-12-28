"""Standalone differential checks for engine.make."""

from random import Random

from engine import make


def reference(values, left, right):
    if left == right:
        return (None, None)
    best = left
    for i in range(left + 1, right):
        if values[i] < values[best]:
            best = i
    return (values[best], best)


def check(engine, values, request):
    expected = tuple(reference(values, left, right) for left, right in request)
    reply = engine.apply(request)
    assert type(reply) is tuple and reply == expected
    for pair in reply:
        assert type(pair) is tuple
        if pair != (None, None):
            assert type(pair[0]) is type(pair[1]) is int


def check_examples():
    a = (9, -4, 8, -4, 7, -4, 6)
    b = (10**9,)
    x, y = make(a), make(b)
    request = ((0, 7), (2, 7), (4, 7), (2, 2), (7, 7), (0, 7))
    expected = ((-4, 1), (-4, 3), (-4, 5), (None, None), (None, None), (-4, 1))
    saved = x.apply(request)
    assert saved == expected
    check(y, b, ((0, 0), (0, 1), (1, 1)))
    check(x, a, ())
    check(x, a, ((1, 2), (0, 1)))
    check(y, b, ())
    check(x, a, request)
    del x, y
    assert saved == expected


def check_edges():
    for n in (31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257):
        values = tuple(range(n, 0, -1))
        check(make(values), values, ((0, n), (0, n - 1), (1, n), (n, n)))

    # Clip a winner at either end, including ties across the three pieces.
    for left, right, changes in (
        (31, 65, {30: -8, 65: -7, 32: -2, 64: -2}),
        (31, 65, {30: -8, 31: -8, 32: -8}),
        (29, 65, {28: -8, 30: -8, 32: -8}),
        (31, 65, {65: -8, 64: -2}),
        (1, 64, {0: -8, 63: -2, 64: -9}),
        (32, 96, {31: -9, 32: -2, 95: -2, 96: -9}),
        (31, 161, {0: -8, 63: -3, 128: -3, 160: -3}),
        (127, 161, {126: -8, 160: -3}),
    ):
        values = tuple(changes.get(i, 9) for i in range(161))
        check(make(values), values, ((left, right),))

    n = 513
    for values in (tuple(range(n)), tuple(range(n, 0, -1)), (7,) * n,
                   tuple(i % 17 - 8 for i in range(n))):
        engine = make(values)
        for left in (0, 1, 30, 31, 32, 33, 63, 64, 255, 480, 512, n):
            lengths = (0, 1, 2, 31, 32, 33, 63, 64, 65, 95, 96, 97,
                       127, 128, 129, 160, 224, 255, 256, 257, 512, n - left)
            check(engine, values, tuple((left, left + d) for d in lengths if left + d <= n))


def check_random(seed):
    rng = Random(seed)

    def draw(bound):
        return int(rng.random() * bound)

    n = 2048 + draw(2048)
    data = [draw(41) - 20 for _ in range(n)]
    data[31] = data[-1] = -(10**9)
    values = tuple(data)
    engine = make(values)
    saved = engine.apply(((0, n), (1, n - 1)))
    for _ in range(64):
        request = [(n, n), (0, n)]
        for _ in range(1 + draw(16)):
            left = draw(n + 1)
            request.append((left, left + draw(n - left + 1)))
        check(engine, values, tuple(request))
    del engine
    assert saved == ((-(10**9), 31), (-(10**9), 31))


if __name__ == "__main__":
    check_examples()
    check_edges()
    check_random(1)
    check_random(2)
    print("OK")
