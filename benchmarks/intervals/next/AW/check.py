"""Run with python3 -B check.py /path/to/interval.py after source review."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("inspected opaque value")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = forbidden


def mixed(base, seed, size, width, states):
    rng = Random(seed)
    data = [Opaque(i % 7) for i in range(size)]
    zero = Opaque(())

    def scan(piece, start, q):
        assert type(piece) is tuple and piece
        path = []
        for i, x in enumerate(piece, start):
            path.append((i, x.value, q))
            q = (3*q + x.value + i) % states
        return q, Opaque(tuple(path))

    def join(a, b):
        return Opaque(a.value + b.value)

    args = tuple(data), scan, join, zero
    actual = make(base, *args, width=width, states=states)
    original = base(*args, width=width, states=states)
    saved = []

    def check(method, a, b, q):
        path = []
        indices = range(a, b) if method == "query" else (a,) * b
        start = q
        for i in indices:
            v = data[i].value
            path.append((i, v, q))
            q = (3*q + v + i) % states
        for obj in (actual, original):
            reply = getattr(obj, method)(a, b, start)
            assert type(reply) is tuple and len(reply) == 2
            assert type(reply[0]) is int and reply[0] == q
            assert type(reply[1]) is Opaque and reply[1].value == tuple(path)
            if not path:
                assert reply[1] is zero
        if len(saved) < 24:
            saved.append((actual.query(0, size, start), tuple(x.value for x in data)))

    check("query", 0, size, 0)
    if size:
        # Cold admission, both directions, clipped leaves and state changes.
        for left in range(min(5, size)):
            for right in range(size - left, max(0, size - left - 8), -1):
                check("query", left, left + right, left % states)
        for i in (0, size // 2, size - 1):
            for t in range(5):
                edits = ((i, Opaque(70 + t)),)
                if t >= 2:
                    edits += ((i, Opaque(50 - t)),)
                actual.replace(edits)
                original.replace(edits)
                data[i] = edits[-1][1]
                check("query", 0, size, 0)
                if size > 3:
                    check("query", 1, size - 1, 0)
        for t in range(140):
            q = rng.randrange(states)
            if t % 31 == 0:
                assert actual.clear() is original.clear() is None
            if t % 7 == 0:
                i = rng.randrange(size)
                changes = [(i, data[i]), (i, Opaque(100)), (i, Opaque(t))]
                if t % 35 == 0:
                    changes.extend((j, Opaque(j + t)) for j in range(size))
                edits = tuple(changes)
                assert actual.replace(edits) is original.replace(edits) is None
                for i, value in edits:
                    data[i] = value
                check("query", 0, size, q)
            a, b = sorted((rng.randrange(size + 1), rng.randrange(size + 1)))
            check("query", a, b, q)
            check("repeat", t % min(3, size), rng.randrange(45), q)
    assert actual.replace(()) is None
    del actual, original
    for (_, result), values in saved:
        assert tuple(entry[1] for entry in result.value) == values


def large(base):
    # Noncommuting permutations and a length. Independent doubling over
    # complete state maps verifies astronomical counts without enumeration.
    n = 13
    identity = (0, (0, 1, 2))

    def join(x, y):
        return x[0] + y[0], tuple(y[1][i] for i in x[1])

    def step(q, v, pos):
        perm = (1, 0, 2) if (q + pos + v) % 3 else (0, 2, 1)
        return (q + 1 if q < n - 1 else (v + pos) % n), (1, perm)

    def scan(piece, pos, state):
        out = identity
        for j, value in enumerate(piece, pos):
            state, add = step(state, value, j)
            out = join(out, add)
        return state, out

    data = (0, 3)
    actual = make(base, data, scan, join, identity, states=n)
    original = base(data, scan, join, identity, states=n)
    for pos, item in ((1, 3), (0, 0), (1, 11), (0, 7)):
        edits = ((pos, 12), (pos, item))
        actual.replace(edits)
        original.replace(edits)
        powers = [[step(q, item, pos) for q in range(n)]]
        for _ in range(62):
            prev = powers[-1]
            powers.append([(prev[j][0], join(x, prev[j][1])) for j, x in prev])
        for count in (2**63-1, 0, 1, 3, 5, 8, 12, 13, 14, 2**40, 10**12+27):
            for state in range(n):
                q, total = state, identity
                for bit in range(count.bit_length()):
                    if count & (1 << bit):
                        q, gain = powers[bit][q]
                        total = join(total, gain)
                assert actual.repeat(pos, count, state) == (q, total)
                assert original.repeat(pos, count, state) == (q, total)


def retirement(base):
    # Force budget retirement and check that a legitimate None contribution
    # works even when it occurs in a cached lap or an interval boundary.
    def scan(piece, start, q):
        return (q + len(piece)) % 7, None

    obj = make(base, (None,) * 513, scan, lambda a, b: None, None, width=1, states=7)
    for q in range(7):
        assert obj.query(0, 513, q) == ((q + 513) % 7, None)
    for i in range(70):
        assert obj.repeat(i, 10**12 + i, 2) == ((2 + 10**12 + i) % 7, None)
    assert obj.query(1, 122, 5) == (0, None)


def counts(factory, kind):
    # Counters only observe callback work and never change an answer.
    tally = [0, 0, 0]

    def scan(piece, start, q):
        tally[0] += 1
        tally[1] += len(piece)
        return (q + len(piece)) % states, sum(piece)

    def join(a, b):
        tally[2] += 1
        return a + b

    states = 17 if kind == "cycle" else 1
    size = 32768 if kind == "adverse" else 2048
    obj = factory(tuple(range(size)), scan, join, 0, width=16, states=states)
    if kind == "cycle":
        for i in range(states):
            n = 10**12 + i
            assert obj.repeat(3, n, i) == ((i + n) % states, 3*n)
    elif kind == "edits":
        expected = sum(range(size))
        for t in range(48):
            obj.replace(((1000, 1001 + t),))
            expected += 1
            assert obj.query(0, size) == (0, expected)
    else:
        if kind == "windows":
            jobs = [(16*a, 16*b) for a in range(1, 11) for b in range(110, 120)]
        else:
            # Five interleaved regions can exceed the admission history.
            jobs = [(400*j + i, 400*j + 350) for i in range(10) for j in range(5)]
        for a, b in jobs:
            assert obj.query(a, b) == (0, sum(range(a, b)))
    return tuple(tally)


def main():
    spec = spec_from_file_location("reviewed", sys.argv[1])
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states in (1, 5):
            for n, width in ((0, 1), (1, 3), (8, 1), (23, 4), (53, 3), (71, 8)):
                mixed(base, seed, n, width, states)
    large(base)
    retirement(base)
    for kind in ("windows", "edits", "cycle", "adverse"):
        print(kind, "scan calls, input positions, joins")
        for factory in (base, lambda *a, **kw: make(base, *a, **kw)):
            print(counts(factory, kind))
    print("Differential checks passed.")


if __name__ == "__main__":
    main()
