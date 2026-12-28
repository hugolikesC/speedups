"""Check valid calls and count callback inputs. Supply interval.py as argv[1]."""

import importlib.util
import sys
from itertools import product
from random import Random

from candidate import make


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("unexpected inspection")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __iter__ = __repr__ = __getitem__ = forbidden


def step(code, pos, state, size):
    if code % 3 == 0:
        end = (state + 1) % size
    elif code % 3 == 1:
        end = state // 2
    else:
        end = (3 * state + pos + code) % size
    sign = -1 if (state + code + pos) % 3 == 1 else 1
    return end, sign, 3 * state - code - 2 * pos + 1


def callbacks(size, counts):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        counts[0] += len(piece)
        a, b = 1, 0
        for i, item in enumerate(piece, offset):
            state, s, d = step(tuple.__getitem__(item, 0), i, state, size)
            a, b = s * a, s * b + d
        return state, Opaque((a, b))

    def join(left, right):
        counts[1] += 1
        a, b = tuple.__getitem__(left, slice(None))
        c, d = tuple.__getitem__(right, slice(None))
        return Opaque((c * a, c * b + d))

    return scan, join


def oracle(items, size, state, pos, count, repeated):
    # Evaluate the map on two inputs. A whole lap is either a translation
    # or a reflection, whose square is the identity.
    seen, path = {}, []
    x, y = 0, 1
    while count:
        if repeated and state in seen:
            start = seen[state]
            q, r = divmod(count, len(path) - start)
            t, u = 0, 1
            for _, a, b in path[start:]:
                t, u = a * t + b, a * u + b
            if u > t:
                x, y = x + q * t, y + q * t
            elif q % 2:
                x, y = t - x, t - y
            for _, a, b in path[start:start + r]:
                x, y = a * x + b, a * y + b
            state = path[start + r][0]
            break
        seen[state] = len(path)
        end, a, b = step(items[pos], pos, state, size)
        path.append((state, a, b))
        x, y = a * x + b, a * y + b
        state = end
        pos += not repeated
        count -= 1
    return state, (y - x, x)


def unpack(answer):
    assert type(answer) is tuple and len(answer) == 2
    assert type(answer[0]) is int and type(answer[1]) is Opaque
    return answer[0], tuple.__getitem__(answer[1], slice(None))


def exercise(base, size, width, seed):
    rng = Random(seed)
    items = list(range(77))
    data = tuple(Opaque((x,)) for x in items)
    identity = Opaque((1, 0))
    scan, join = callbacks(size, [0, 0])
    other = base(data, scan, join, identity, width=width, states=size)
    test = make(base, data, scan, join, identity, width=width, states=size)
    saved = []
    for i in range(180):
        state = rng.randrange(size)
        if i in (61, 143):
            assert test.clear() is other.clear() is None
        if i % 13 == 6:
            k = rng.randrange(len(items))
            positions = (k, 0, k, 76) if i != 71 else tuple(range(len(items)))
            edits = tuple((p, Opaque((rng.randrange(20),))) for p in positions)
            for p, obj in edits:
                items[p] = tuple.__getitem__(obj, 0)
            assert test.replace(edits) is other.replace(edits) is None
        if i % 2:
            index = rng.choice((0, 1, 2, rng.randrange(len(items))))
            count = rng.choice((0, 1, 2, 7, 8, size, size + 3, 321, 2**63 - 1))
            expected = oracle(items, size, state, index, count, True)
            a = test.repeat(index, count, state)
            b = other.repeat(index, count, state)
        else:
            lo = rng.randrange(78)
            hi = rng.randrange(lo, 78)
            if i % 8 == 0:
                lo, hi = 0, len(items)
            expected = oracle(items, size, state, lo, hi - lo, False)
            a = test.query(lo, hi, state)
            b = other.query(lo, hi, state)
        assert unpack(a) == expected == unpack(b)
        saved.append((a, expected))
    assert test.replace(()) is None
    assert test.query(3, 3)[1] is identity and test.repeat(0, 0)[1] is identity
    del test, other
    assert all(unpack(answer) == value for answer, value in saved)


def costs(base, cycle):
    size, n = (31, 1) if cycle else (65, 64)
    items = (Opaque((0,)),) * n
    for original in (True, False):
        meter = [0, 0]
        scan, join = callbacks(size, meter)
        args = items, scan, join, Opaque((1, 0))
        engine = (base(*args, states=size, width=8) if original else
                  make(base, *args, states=size, width=8))
        for j in range(size if cycle else 2 * size):
            state = j % size
            count = 31 * 2**40 if cycle else n
            answer = engine.repeat(0, count, state) if cycle else engine.query(0, n, state)
            assert unpack(answer) == oracle((0,) * n, size, state, 0, count, cycle)
        print("cycle" if cycle else "churn", "base" if original else "candidate",
              meter[0], "scanned items", meter[1], "joins")


def extensions(base):
    items = tuple(range(193))
    data = tuple(Opaque((x,)) for x in items)
    for size in (1, 5):
        for original in (True, False):
            meter = [0, 0]
            scan, join = callbacks(size, meter)
            args = data, scan, join, Opaque((1, 0))
            engine = (base(*args, states=size, width=16) if original else
                      make(base, *args, states=size, width=16))
            for length in range(32, 194):
                lo = len(items) - length if size == 1 else 0
                answer = engine.query(lo, lo + length, size - 1)
                assert unpack(answer) == oracle(items, size, size - 1, lo, length, False)
            print("extension", size, "states", "base" if original else "candidate",
                  meter[0], "scanned items", meter[1], "joins")


def small_orbits(base):
    # Distinct tokens expose rotations, duplicated steps and reversed order.
    for mapping in product(range(3), repeat=3):
        def scan(piece, offset, state):
            tokens = []
            for i, link in enumerate(piece, offset):
                tokens.append((i, state))
                state = link[state]
            return state, tuple(tokens)

        index = make(base, (mapping,) * 2, scan, tuple.__add__, (), states=3)
        for start in (2, 0, 1):
            path, state = [], start
            for count in range(32):
                assert index.repeat(1, count, start) == (state, tuple(path))
                path.append((1, state))
                state = mapping[state]
            assert index.repeat(1, 1, start) == (mapping[start], ((1, start),))


def main(path):
    spec = importlib.util.spec_from_file_location("interval_reference", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for size, width in ((1, 1), (2, 6), (8, 8), (9, 5), (17, 111), (129, 3)):
            exercise(base, size, width, seed)
    empty = make(base, (), none_scan, none_join, None)
    assert empty.query(0, 0) == (0, None)
    many = make(base, (None,) * 140, none_scan, none_join, None, width=7)
    for i in range(140):
        assert many.repeat(i, 2**63 - 1) == (0, None)
    assert many.repeat(0, 2**63 - 1) == many.query(0, 140) == many.query(0, 139) == (0, None)
    sparse = make(base, (None,), none_scan, none_join, None, states=10**9)
    assert sparse.repeat(0, 2**63 - 1, 999999999) == (999999999, None)
    small_orbits(base)
    costs(base, True)
    costs(base, False)
    extensions(base)
    print("checks passed")


def none_scan(piece, offset, state):
    return state, None


def none_join(left, right):
    return None


if __name__ == "__main__":
    main(sys.argv[1])
