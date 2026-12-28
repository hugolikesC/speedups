"""Run with the path to the trusted interval.py as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box(tuple):
    """Immutable unhashable data. Only callbacks and the oracle open it."""
    __slots__ = ()
    __hash__ = None

    def _forbidden(self, *args):
        raise AssertionError("opaque comparison, conversion or iteration")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = _forbidden
    __iter__ = __repr__ = __str__ = __bool__ = _forbidden


def callbacks(meter):
    # Contributions are affine maps on integers modulo 1009. Apply left first.
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        meter[0] += len(piece)
        a, b = 1, 0
        for i, item in enumerate(piece, offset):
            state, scale, shift = item[state]
            a, b = scale * a % 1009, (scale * b + shift + i) % 1009
        return state, Box((a, b))

    def join(f, g):
        meter[1] += 1
        return Box((f[0] * g[0] % 1009, (g[0] * f[1] + g[1]) % 1009))

    return scan, join, Box((1, 0))


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2
    state, value = pair
    assert type(state) is int and type(value) is Box
    assert type(value[0]) is type(value[1]) is int and len(value) == 2
    return state, value[0], value[1]


def brute(data, indices, state):
    # Evaluate at 0 and 1 to recover the affine coefficients independently.
    zero, one = 0, 1
    for i in indices:
        state, scale, shift = data[i][state]
        zero = (scale * zero + shift + i) % 1009
        one = (scale * one + shift + i) % 1009
    return state, (one - zero) % 1009, zero


def long_run(data, index, count, state):
    # Square a complete transition table instead of following an orbit.
    table = [(s, a, (b + index) % 1009)
             for s, a, b in data[index][:]]
    a, b = 1, 0
    while count:
        if count & 1:
            state, m, t = table[state]
            a, b = a * m % 1009, (m * b + t) % 1009
        count >>= 1
        table = [(table[s][0], table[s][1] * m % 1009,
                  (table[s][1] * t + table[s][2]) % 1009)
                 for s, m, t in table]
    return state, a, b


def exercise(base, rng, states, width, n):
    def item():
        return Box((rng.randrange(states), rng.randrange(1, 40), rng.randrange(-8, 8))
                   for _ in range(states))

    data = [item() for _ in range(n)]
    args = (tuple(data), *callbacks([0, 0]))
    engine = make(base, *args, width=width, states=states)
    peer = make(base, *args, width=width, states=states)
    saved = []
    original = brute(data, range(n), 0)
    assert unpack(peer.query(0, n)) == original
    for t in range(100):
        if t % 31 == 30:
            assert engine.clear() is None
        if t % 7 == 2:
            i = rng.randrange(n)
            changes = ((i, item()), (i, data[i]), (i, item()))
            if t % 3 == 0:
                changes += tuple((j, item()) for j in range(0, n, 2))
            assert engine.replace(changes) is None
            for j, x in changes:
                data[j] = x
        state = rng.randrange(states)
        lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        for a, b in ((lo, hi), (0, n), (lo, lo)):
            pair = engine.query(a, b, state)
            expected = brute(data, range(a, b), state)
            assert unpack(pair) == expected
            saved.append((pair, expected))
        i = t % min(n, 3)
        count = (0, 1, 2, states, rng.randrange(100), rng.randrange(1 << 63))[t % 6]
        pair = engine.repeat(i, count, state)
        expected = (brute(data, [i] * count, state) if count <= 100
                    else long_run(data, i, count, state))
        assert unpack(pair) == expected
        saved.append((pair, expected))
        assert unpack(peer.query(0, n)) == original
    assert engine.replace(()) is None
    del engine, peer
    assert all(unpack(pair) == answer for pair, answer in saved)


def orbit_checks(base):
    # Two tails meet the same three-state cycle. A fixed point is disjoint.
    edges = (1, 2, 3, 4, 2, 1, 5, 7)
    item = Box((t, s + 2, 3 - s) for s, t in enumerate(edges))
    data = (item, item)
    engine = make(base, data, *callbacks([0, 0]), states=len(edges))
    for i in (1, 0):
        for s in range(len(edges)):
            for n in (257, 1, 2, 3, 4, 5, 6, 7, 8, 9, 18, (1 << 63) - 1):
                assert unpack(engine.repeat(i, n, s)) == long_run(data, i, n, s)
    other = Box((s, 1, 9) for s in range(len(edges)))
    assert engine.replace(((1, other), (0, other), (0, item))) is None
    for i in (0, 1):
        assert unpack(engine.repeat(i, 257)) == long_run((item, other), i, 257, 0)
    assert engine.clear() is None
    assert unpack(engine.repeat(1, 257)) == long_run((item, other), 1, 257, 0)


def counts(base, count, starts):
    size = 127
    ring = Box(((s + 1) % size, s + 2, 3 * s) for s in range(size))
    data = (ring,)
    control, candidate = [0, 0], [0, 0]
    original = base(data, *callbacks(control), states=size)
    test = make(base, data, *callbacks(candidate), states=size)
    for s in range(starts):
        actual = unpack(test.repeat(0, count, s))
        assert actual == unpack(original.repeat(0, count, s))
        if s == 0:
            assert actual == long_run(data, 0, count, s)
            print("cold", count, "base", control, "candidate", candidate)
    if starts > 1:
        print("all starts", starts, "base", control, "candidate", candidate)


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for states, width, n in ((1, 1, 17), (3, 3, 28), (13, 5, 47), (6, 8, 3)):
            exercise(base, rng, states, width, n)
    orbit_checks(base)
    null = make(base, (), lambda p, i, s: (s, None), lambda a, b: None, None)
    assert null.query(0, 0) == (0, None)
    null = make(base, (None,) * 137, lambda p, i, s: (s, None), lambda a, b: None,
                None, width=2)
    for i in range(137):
        assert null.repeat(i, (1 << 63) - 1) == (0, None)
    assert null.repeat(0, 99) == (0, None)
    counts(base, 127, 1)
    counts(base, (1 << 63) - 1, 127)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
