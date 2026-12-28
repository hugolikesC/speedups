"""Standalone differential checks for the range engine."""

from random import Random

from engine import make


def reference(values, left, right):
    if left == right:
        return None, None
    best = left
    for i in range(left + 1, right):
        if values[i] < values[best]:
            best = i
    return values[best], best


def check(engine, values, request):
    expected = tuple(reference(values, *bounds) for bounds in request)
    answer = engine.apply(request)
    assert type(answer) is tuple and answer == expected, (request, answer, expected)
    assert all(type(p) is tuple and all(x is None or type(x) is int for x in p)
               for p in answer)
    return answer, expected


def edges():
    for n in (1, 31, 32, 33, 63, 64, 65, 97, 256, 289):
        cuts = [i for i in range(n + 1) if i % 32 in (0, 1, 31) or i == n]
        spans = tuple((a, b) for a in cuts for b in cuts if a <= b)
        for values in ((4,) * n, tuple(range(n)), tuple(range(n, 0, -1))):
            engine = make(values)
            check(engine, values, ())
            for i in range(0, len(spans), 64):
                check(engine, values, spans[i:i + 64])

    # Both clipped edges hide lower values. The first tie moves between
    # the left edge, interior and right edge as the query shrinks.
    data = [10**9] * 193
    for i in (0, 190):
        data[i] = -(10**9)
    for i in (30, 65, 160):
        data[i] = -7
    values = tuple(data)
    spans = ((1, 190), (31, 190), (90, 190), (30, 191), (1, 193), (0, 193))
    for order in (spans, spans[::-1]):
        check(make(values), values, order)


def eviction():
    values = tuple((i * 53) % 17 for i in range(257))
    engine = make(values)
    initial = ((1, 256), (257, 257), (1, 256), (0, 257))
    saved, expected = check(engine, values, initial)
    # More than two memo capacities, with resets inside batches.
    for left in range(144):
        request = tuple((left, left + width) for width in range(41, 105))
        check(engine, values, request)
    check(engine, values, initial)
    del engine
    assert saved == expected


def stream(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    n = 1024 + draw(1024)
    low = -1 - draw(100)
    values = tuple(low if i in (5, n - 1) else draw(101) for i in range(n))
    return values, tuple(
        ((0, n), (n, n), (0, n), (5, 6), (0, 1024)) +
        tuple(tuple(sorted((draw(n + 1), draw(n + 1)))) for _ in range(12 + draw(17)))
        for _ in range(64)
    )


def interleave():
    a, batches_a = stream(1)
    b, batches_b = stream(2)
    first, second = make(a), make(b)
    saved = []
    for i, (qa, qb) in enumerate(zip(batches_a, batches_b)):
        saved.append(check(first, a, qa))
        saved.append(check(second, b, qb))
        if i % 4 == 0:
            check(first, a, qa[::-1])
    del first, second
    assert all(answer == expected for answer, expected in saved)


if __name__ == "__main__":
    edges()
    eviction()
    interleave()
    print("ok")
