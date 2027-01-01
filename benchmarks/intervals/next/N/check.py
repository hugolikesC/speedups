"""Exact differential checks and callback counts, without clocks."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from candidate import make


def load(path):
    spec = spec_from_file_location("interval_reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Interval


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque object")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __repr__ = __str__ = __bool__ = __iter__ = __setattr__ = forbidden


def compose(a, b):
    # Apply the left affine map and then the right, modulo a small integer.
    return b[0] * a[0] % 4093, (b[0] * a[1] + b[1]) % 4093


def step(item, i, s, size):
    x = item.payload
    if x == 1:
        q = s + 1 if s + 1 < size else size // 4
    else:
        q = (s * (x + 1) + 7 * i + x * x) % size
    return q, (x + i + 2 * s + 1, i + 3 * s + 5 * x)


def callbacks(size):
    def scan(piece, offset, s):
        assert type(piece) is tuple and piece
        result = (1, 0)
        for i, item in enumerate(piece, offset):
            s, v = step(item, i, s, size)
            result = compose(result, v)
        return s, Opaque(result)

    def join(a, b):
        return Opaque(compose(a.payload, b.payload))

    return scan, join, Opaque((1, 0))


def plain_query(data, lo, hi, s, size):
    value = (1, 0)
    for i in range(lo, hi):
        s, x = step(data[i], i, s, size)
        value = compose(value, x)
    return s, value


def plain_repeat(data, i, n, s, size):
    # Independently square an entire table, including unreachable states.
    value = (1, 0)
    table = [step(data[i], i, q, size) for q in range(size)]
    while n:
        if n & 1:
            s, x = table[s]
            value = compose(value, x)
        n >>= 1
        if n:
            table = [(table[q][0], compose(x, table[q][1])) for q, x in table]
    return s, value


def verify(pair, answer):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert pair[0] == answer[0]
    if type(answer[1]) is tuple:
        assert type(pair[1]) is Opaque
        a = pair[1].payload
        assert type(a) is tuple and a == answer[1] and all(type(i) is int for i in a)
    else:
        assert pair[1] is answer[1]


def exercise(base, seed):
    rng = Random(seed)
    saved = []
    for size, width, n in ((1, 1, 0), (1, 1, 1), (1, 1, 13), (1, 3, 23),
                           (1, 8, 65), (1, 128, 15), (7, 2, 17), (9, 23, 26)):
        data = [Opaque(rng.randrange(8)) for _ in range(n)]
        params = tuple(data), *callbacks(size)
        engines = (base(*params, width=width, states=size),
                   make(base, *params, width=width, states=size))

        def call(op, args, expected):
            for engine in engines:
                reply = getattr(engine, op)(*args)
                if expected is None:
                    assert reply is None
                else:
                    verify(reply, expected)
                    saved.append((reply, expected))

        def query(lo, hi):
            s = rng.randrange(size)
            call("query", (lo, hi, s), plain_query(data, lo, hi, s, size))

        for lo in range(min(n, 23) + 1):
            for hi in range(lo, min(n, 23) + 1):
                query(lo, hi)
        query(0, n)
        if not n:
            call("replace", ((),), None)
            call("clear", (), None)
            continue
        for turn in range(45):
            i, s = rng.randrange(n), rng.randrange(size)
            count = rng.choice((0, 1, 2, 5, 11, (1 << 63) - 1, rng.getrandbits(45)))
            call("repeat", (i, count, s), plain_repeat(data, i, count, s, size))
            if turn % 3 == 0:
                edits = [(i, Opaque(5)), (i, data[i]), (i, Opaque(rng.randrange(8)))]
                edits.extend((rng.randrange(n), Opaque(rng.randrange(8)))
                             for _ in range(rng.randrange(6)))
                for pos, x in edits:
                    data[pos] = x
                call("replace", (tuple(edits),), None)
                call("replace", (((i, data[i]),),), None)
                call("repeat", (i, count, s), plain_repeat(data, i, count, s, size))
            if turn in (10, 31):
                call("clear", (), None)
            query(*sorted((rng.randrange(n + 1), rng.randrange(n + 1))))
            query(0, n)
    for reply, expected in saved:
        verify(reply, expected)
    return len(saved)


def check_periods(base):
    # In the second monoid C^4 is C^2 but C^3 differs from C^2.
    pool = tuple(Opaque(i) for i in range(4))
    for cutoff in (0, 2):
        def norm(n):
            return n % 4 if not cutoff else min(n, 2 + n % 2)

        def join(a, b):
            return pool[norm(a.payload + b.payload)]

        def scan(piece, offset, state):
            return state, pool[norm(len(piece))]

        engine = make(base, (pool[1],), scan, join, pool[0])
        for n in ((1 << 63) - 1, 1 << 62, *range(600)):
            verify(engine.repeat(0, n), (0, pool[norm(n)]))


def finite_maps(base):
    # All three-state successor graphs. The emissions are functions on
    # three symbols. A complete turn may fix a prefix while a partial
    # turn changes it, e.g. the transient 0 followed by the ring 1, 2.
    maps = tuple(product(range(3), repeat=3))
    pool = {a: Opaque(a) for a in maps}
    weights = (pool[0, 0, 0], pool[1, 0, 2], pool[2, 0, 1])
    unit = pool[0, 1, 2]

    def join(a, b):
        return pool[tuple(b.payload[i] for i in a.payload)]

    def scan(piece, offset, s):
        x = unit
        for item in piece:
            x = join(x, weights[s])
            s = item.payload[s]
        return s, x

    for graph in maps:
        engine = make(base, (Opaque(graph),), scan, join, unit, states=3)
        for start in (0, 2, 1):
            for n in range(18, -1, -1):
                q, x = start, unit.payload
                for _ in range(n):
                    x = tuple(weights[q].payload[i] for i in x)
                    q = graph[q]
                verify(engine.repeat(0, n, start), (q, pool[x]))


def counts(base, name, items, ops, functions, states=1, width=8):
    scan, join, empty = functions
    totals = []
    for original in (True, False):
        work = [0, 0, 0]

        def measured_scan(piece, offset, s):
            work[0] += len(piece)
            work[1] += 1
            return scan(piece, offset, s)

        def measured_join(a, b):
            work[2] += 1
            return join(a, b)

        args = items, measured_scan, measured_join, empty
        factory = base if original else lambda *a, **kw: make(base, *a, **kw)
        engine = factory(*args, states=states, width=width)
        retained = []
        for op, args, expected in ops:
            reply = getattr(engine, op)(*args)
            if expected is None:
                assert reply is None
            else:
                verify(reply, expected)
                retained.append((reply, expected))
        for reply, expected in retained:
            verify(reply, expected)
        totals.append(tuple(work))
    print(name, *totals)


def examples(base):
    print("Work as (items scanned, scan calls, joins) for original then candidate")
    ring = tuple(Opaque(i) for i in (0, 2, 3, 1))
    n = (1 << 63) - 1
    ops = [("repeat", (3, n, s), plain_repeat(ring, 3, n, s, 41)) for s in range(41)]
    counts(base, "Ten steps and a 31-state cycle", ring, ops, callbacks(41), states=41)
    varied = Random(1)
    requests = [(varied.getrandbits(61), varied.randrange(41)) for _ in range(64)]
    ops = [("repeat", (3, k, s), plain_repeat(ring, 3, k, s, 41)) for k, s in requests]
    counts(base, "Varied lengths and starts", ring, ops, callbacks(41), states=41)
    ops = [("repeat", (3, n, 0), plain_repeat(ring, 3, n, 0, 121))
           for n in range(48, 120)]
    counts(base, "Growing open walk", ring, ops, callbacks(121), states=121)
    counts(base, "Shrinking open walk", ring, ops[::-1], callbacks(121), states=121)

    def first(a, b):
        return b if a is None else a

    def scan(piece, offset, s):
        return s, next((x for x in piece if x is not None), None)

    stop = Opaque("stopped")

    def stop_scan(piece, offset, s):
        return 1, stop if s == 0 else len(piece)

    def stop_join(a, b):
        return stop if a is stop or b is stop else a + b

    absorbing = stop_scan, stop_join, 0
    counts(base, "Absorbing prefix", (False,), [("repeat", (0, n), (1, stop))],
           absorbing, states=2)
    test = make(base, (False,), *absorbing, states=2)
    verify(test.repeat(0, n), (1, stop))
    assert test.repeat(0, n, 1) == (1, n)
    verify(test.repeat(0, n - 1), (1, stop))

    funcs = scan, first, None
    counts(base, "Absorbing product", (False,), [("repeat", (0, n), (0, False))], funcs)
    typed = make(base, (None, None, None), *funcs, width=1)
    for token in (None, False, 0, True, 1, None):
        assert typed.replace(((0, 8), (0, token))) is None
        verify(typed.query(0, 3), (0, token))
        verify(typed.repeat(0, n), (0, token))
    rng = Random(2)
    items = tuple(Opaque(i) for i in range(1024))
    spans = [(rng.randrange(64) * 8, rng.randrange(65, 129) * 8) for _ in range(128)]
    ops = [("query", (a, b), (0, items[a])) for a, b in spans]
    counts(base, "Static crossing ranges", items, ops, funcs)
    full = ("query", (0, len(items)), (0, items[0]))
    ops = [full]
    for i in range(1, 128, 2):
        ops.extend((("replace", (((i * 8, Opaque(i)),),), None), full))
    counts(base, "Edits in right siblings", items, ops, funcs)
    counts(base, "Adverse single full query", items, [full], funcs)


if __name__ == "__main__":
    reference = load(sys.argv[1])
    print("Retained replies checked", sum(exercise(reference, s) for s in (1, 2)))
    check_periods(reference)
    finite_maps(reference)
    examples(reference)
    print("All checks passed")
