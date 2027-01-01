"""Differential checks for a trusted interval.py supplied as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box(tuple):
    """Only the test callbacks and the independent oracle know this format."""

    __slots__ = ()
    __hash__ = None

    def __new__(cls, *fields):
        return tuple.__new__(cls, fields)

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected")

    __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = __bool__ = forbidden


def affine(states):
    # The scan applies a sequence of affine maps in order, modulo a prime.
    def scan(piece, offset, q):
        a, b = 1, 0
        for i, item in enumerate(piece, offset):
            v = item[0]
            f, g = 2 + (v + i + q) % 13, 5 * i - v + 3 * q
            a, b = f * a % 1009, (f * b + g) % 1009
            q = (q + v + i) % states if v else i % states
        return q, Box(a, b)

    def join(x, y):
        return Box(y[0] * x[0] % 1009, (y[0] * x[1] + y[1]) % 1009)

    return scan, join, Box(1, 0)


def first(piece, offset, state):
    return state, next((x for x in piece if x is not None), None)


def prefer(x, y):
    return y if x is None else x


def snapshot(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    q, x = pair
    if x is None:
        return q, None
    assert type(x) is Box and all(type(v) is int for v in x)
    return q, tuple(x)


def power(item, index, count, q, states, scan, join, unit):
    # Independent dense transition table. Square every state, even unused ones.
    value = unit
    edges = [scan((item,), index, r) for r in range(states)]
    while count:
        if count & 1:
            q, x = edges[q]
            value = join(value, x)
        count >>= 1
        if count:
            edges = [(edges[r][0], join(x, edges[r][1])) for r, x in edges]
    return q, value


class Test:
    def __init__(self, items, ops, width, states=1):
        self.items, self.ops, self.states = list(items), ops, states
        self.saved = []
        self.work = [[0, 0, 0], [0, 0, 0]]
        self.views = []
        scan, join, unit = ops
        for factory, work in zip((base, lambda *a, **kw: make(base, *a, **kw)), self.work):
            def counted(piece, offset, q, work=work):
                assert type(piece) is tuple and piece and type(offset) is type(q) is int
                work[0] += len(piece)
                work[1] += 1
                return scan(piece, offset, q)

            def combine(x, y, work=work):
                work[2] += 1
                return join(x, y)

            self.views.append(factory(items, counted, combine, unit, width=width, states=states))

    def ask(self, a, b, state=0, *, repeat=False):
        scan, join, unit = self.ops
        if repeat:
            ref = power(self.items[a], a, b, state, self.states, *self.ops)
        elif a == b:
            ref = state, unit
        else:
            ref = scan(tuple(self.items[a:b]), a, state)
        expected = snapshot(ref)
        for view in self.views:
            answer = view.repeat(a, b, state) if repeat else view.query(a, b, state)
            assert snapshot(answer) == expected, (a, b, state, repeat)
            if (repeat and b == 0) or (not repeat and a == b):
                assert answer[1] is unit
            self.saved.append((answer, expected))

    def edit(self, *pairs):
        for view in self.views:
            result = view.replace(pairs)
            assert result is None
        for i, item in pairs:
            self.items[i] = item

    def clear(self):
        for view in self.views:
            result = view.clear()
            assert result is None

    def finish(self, label=None):
        self.clear()
        assert all(snapshot(pair) == expected for pair, expected in self.saved)
        if label:
            print(label, *self.work)
        return len(self.saved) // 2


def mixed():
    rng = Random(1)
    replies = 0
    for n, w, s in ((0, 2, 2), (1, 5, 1), (26, 1, 1), (19, 3, 3),
                    (43, 4, 5), (96, 7, 1), (137, 8, 2)):
        t = Test(tuple(Box(rng.randrange(-4, 5)) for _ in range(n)), affine(s), w, s)
        t.ask(0, n)
        t.edit()
        if n <= 26:
            for i in range(n + 1):
                for j in range(i, n + 1):
                    t.ask(i, j, rng.randrange(s))
        for _ in range(130 if n else 0):
            j = rng.randrange(n)
            q = rng.randrange(s)
            kind = rng.randrange(10)
            if kind == 0:
                t.clear()
            elif kind <= 3:
                pairs = tuple((rng.randrange(n), Box(rng.randrange(-5, 6)))
                              for _ in range(rng.randrange(5)))
                t.edit((j, Box(-2)), *pairs, (j, Box(7)), (j, Box(0)))
            elif kind <= 5:
                length = rng.choice((0, 1, 5, 6, 7, 19, 123, (1 << 63) - 1))
                t.ask(j, length, q, repeat=True)
            elif kind <= 7:
                t.ask(j, rng.randrange(j, n + 1), q)
            else:
                t.ask(0, n, q)
        replies += t.finish()
    return replies


def edges():
    # Identity of a winning contribution can hide later changes. Remove the
    # winner and verify that updates to losing children have been retained.
    t = Test((None,) * 89, (first, prefer, None), 5)
    for pos, x in ((8, Box(1)), (13, Box(2)), (13, Box(3)), (48, Box(4)),
                   (8, None), (13, None), (48, None), (0, Box(7))):
        t.ask(7, 84)
        t.edit((pos, x), (pos, x))
        t.ask(7, 84)
    t.edit(*((i, Box(i)) for i in range(7, 84, 5)))
    t.ask(7, 84)
    t.ask(7, 88)
    t.ask(7, 89)
    t.ask(8, 88)
    replies = t.finish()

    # Contribution identity alone says nothing about the final state.
    def silent(piece, offset, q):
        return (q + sum(x[0] for x in piece)) % 5, None

    t = Test((Box(1),) * 39, (silent, prefer, None), 3, 5)
    for i in range(8):
        t.ask(3, 38, i % 5)
        t.edit((4, Box(i)), (30, Box(i + 1)))
    t.ask(4, 2**63 - 1, repeat=True)
    replies += t.finish()

    # A higher square stabilizes, but lower bits still matter.
    bits = Box(0), Box(1)

    def xor(a, b):
        return bits[a[0] ^ b[0]]

    def parity(piece, offset, q):
        return q, bits[sum(x[0] for x in piece) & 1]

    t = Test((bits[1],) * 130, (parity, xor, bits[0]), 2)
    for i in range(130):
        t.ask(i, 1, repeat=True)
    for count in (*range(270), 2**62, 2**63 - 1):
        t.ask(0, count, repeat=True)
    t.edit((0, bits[0]))
    t.ask(0, 2**63 - 1, repeat=True)
    replies += t.finish()

    # The new prefix reaches a different state at the old left endpoint.
    t = Test((Box(1),) * 32, affine(3), 2, 3)
    t.ask(12, 24, 0)
    t.ask(11, 25, 1)
    t.ask(10, 25, 2)
    replies += t.finish()

    # Evict state-tagged cut endpoints, then alternate states after edits.
    t = Test((Box(1),) * 96, affine(17), 1, 17)
    for q in range(17):
        for k in range(32):
            t.ask(k, 96 - k, q)
    for k in range(3):
        t.edit((9, Box(k)), (13, Box(-k)), (88, Box(k + 1)))
        for q in range(17):
            t.ask(1, 95, q)
    return replies + t.finish()


def graph(transitions):
    size = len(transitions)
    scan, join, unit = affine(size)

    def walk(piece, offset, q):
        out = unit
        for i, x in enumerate(piece, offset):
            out = join(out, scan((x,), i, q)[1])
            q = transitions[q]
        return q, out

    t = Test((Box(1), Box(4)), (walk, join, unit), 1, size)
    for q in range(size):
        for n in (2**62 + 15, 0, 1, 2, 3, 4, 5, 6, 8, 11, 24, 2**63 - 1):
            t.ask(1, n, q, repeat=True)
    return t.finish()


def counts():
    print("Each row gives [positions, scans, joins] for Interval then candidate")
    t = Test(tuple(Box(i) for i in range(1024)), (first, prefer, None), 16)
    t.ask(0, 1024)
    for k in range(13):
        t.edit((16 + 32 * k, Box(-k)))
        t.ask(0, 1024)
    replies = t.finish("edited")

    t = Test(tuple(Box(i) for i in range(2048)), affine(1), 16)
    t.ask(1, 2047)
    t.ask(0, 2048)
    for left in range(1, 12):
        for right in range(1, 12):
            t.ask(left, 2048 - right)
    replies += t.finish("overlap")

    # Changes are outside the prior span. Choose entry states that agree at
    # the old left endpoint even though the new offset varies at each step.
    t = Test((Box(1),) * 256, affine(5), 16, 5)
    q = 3
    t.ask(96, 160, q)
    for lo in range(95, 31, -1):
        t.edit((lo, Box(2)))
        q = (q - lo - 2) % 5
        t.ask(lo, 256 - lo, q)
    replies += t.finish("growth")

    t = Test((Box(1),), affine(31), 1, 31)
    rng = Random(2)
    for q in range(31):
        t.ask(0, rng.randrange(2**61, 2**63), q, repeat=True)
    replies += t.finish("cycle")

    # Every first-leaf flip changes all subsequent entry states.
    t = Test((Box(1),) * 256, affine(2), 8, 2)
    t.ask(0, 256)
    for i in range(10):
        t.edit((0, Box(2 - (i & 1))))
        t.ask(0, 256)
    replies += t.finish("cascade")

    # Widely separated edits repeatedly cut into a fresh, unsplit region.
    t = Test((Box(0),) * 512, affine(2), 8, 2)
    t.ask(0, 512)
    for block in (0, 32, 16, 48, 8, 24, 40, 56, 4, 12, 20, 28, 36, 44, 52, 60):
        t.edit((8 * block, Box(block + 1)))
        t.ask(0, 512)
    return replies + t.finish("dispersed")


if __name__ == "__main__":
    base = load("reference", argv[1]).Interval
    make = load("candidate", Path(__file__).with_name("candidate.py")).make
    # All three-state maps, then merging stems and disjoint loops.
    replies = sum(graph(m) for m in product(range(3), repeat=3))
    replies += graph((1, 2, 3, 4, 5, 3, 6, 1, 4, 7))
    replies += mixed() + edges() + counts()
    print("checked", replies, "ordered replies per engine")
