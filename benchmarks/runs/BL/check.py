"""Standalone differential checks using independent binary composition."""

from random import Random

from engine import make


_MAX = (1 << 63) - 1
_UNIT = 10**9


def _reference(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        if not count:
            continue
        dest = [row[symbol] for row in nexts]
        weight = [row[symbol] for row in costs]
        while count:
            if count & 1:
                total += weight[state]
                state = dest[state]
            count >>= 1
            if count:
                weight = [x + weight[y] for x, y in zip(weight, dest)]
                dest = [dest[y] for y in dest]
    return state, total


def _verify(engine, request, expected):
    reply = engine.apply(request)
    assert type(reply) is tuple and all(type(x) is int for x in reply)
    assert reply == expected, (request, reply, expected)
    return reply, expected


def _interleave(spec, requests):
    nexts, costs = spec
    mirror = nexts, tuple(tuple(-x for x in row) for row in costs)
    first, second = make(spec), make(mirror)
    saved = []
    for request in requests:
        state, total = _reference(spec, request)
        saved.append(_verify(first, request, (state, total)))
        saved.append(_verify(second, request, (state, -total)))
    del first, second
    assert all(reply == expected for reply, expected in saved)


def _branches():
    # Two tails merge before a three-cycle. Symbol 1 has zero cycle gain.
    targets = (1, 2, 3, 4, 2, 1, 5, 6, 7, 8, 9, 11)
    weights = (7, -9, -3, 5, 8, 15, 0, -4, -1, 3, 6, -_UNIT)
    spec = (tuple((v, v, 0) for v in targets),
            tuple((x, -2 if i == 4 else x, i) for i, x in enumerate(weights)))
    requests = [(0, ()), (11, ((1, 0),)), (0, ((0, 4),) * 6)]
    counts = (*range(16), 31, 32, 33, (1 << 62) - 1, 1 << 62, (1 << 62) + 1, _MAX)
    for start in range(len(targets)):
        for n in counts:
            requests.append((start, ((0, n),)))
            requests.append((start, ((1, n), (2, 0), (1, 2), (2, 3), (0, n))))
    _interleave(spec, requests)


def _long_tail():
    # The first pass fills and then evicts tables. Revisit earlier symbols.
    end = 4095
    spec = (tuple((min(i + 1, end),) * 16 for i in range(end + 1)),
            tuple(tuple(i - _UNIT + b for b in range(16)) for i in range(end))
            + ((_UNIT,) * 16,))
    engine = make(spec)
    for b in (*range(16), 0, 15, 1):
        for n in (_MAX, 0, 1, 2, 3, 1023, 2048, 4094, 4095, 4096):
            k = min(n, end)
            cost = k * (k - 1) // 2 + k * (b - _UNIT) + (n - k) * _UNIT
            _verify(engine, (0, ((b, n),)), (k, cost))
    for n in range(end):
        _verify(engine, (0, ((1, n),)), (n, n * (n + 1) // 2 - n * _UNIT))


def _mixed(seed):
    rng = Random(seed)
    size, width = 19, 6
    nexts = tuple(tuple(int(rng.random() * size) for _ in range(width))
                  for _ in range(size))
    costs = tuple(tuple(int(rng.random() * (2 * _UNIT + 1)) - _UNIT
                        for _ in range(width)) for _ in range(size))
    options = (0, 1, 2, 3, 4, 9, 17, 18, 19, 20, 21, 75, 1 << 40, _MAX)
    requests = []
    for _ in range(96):
        start = int(rng.random() * size)
        runs = tuple((int(rng.random() * width), options[int(rng.random() * len(options))])
                     for _ in range(int(rng.random() * 18)))
        requests.append((start, runs))
    _interleave((nexts, costs), requests)


def check():
    _branches()
    _mixed(1)
    _mixed(2)
    _long_tail()
    weights = tuple(range(-128, 128))
    single = make((((0,) * 256,), (weights,)))
    runs = tuple((b, _MAX) for b in range(256))
    _verify(single, (0, runs), (0, sum(weights) * _MAX))


if __name__ == "__main__":
    check()
    print("ok")
