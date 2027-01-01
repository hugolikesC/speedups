"""Differential tests and callback input counts. Supply a trusted interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """An immutable value on which generic operations should fail."""
    __slots__ = ("v",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "v", value)

    def forbidden(self, *args):
        raise AssertionError("an opaque value was inspected")

    __setattr__ = __bool__ = __eq__ = __lt__ = __repr__ = __iter__ = __getitem__ = forbidden


def ordered(states):
    # Length, sum and first moment. Swapping two pieces can change the moment.
    def scan(piece, offset, state):
        total = moment = 0
        for i, x in enumerate(piece):
            v = x.v + 7 * state - offset - i
            total += v
            moment += (i + 1) * v
            state = (state * (1 + x.v % 3) + offset + i + x.v) % states
        return state, Box((len(piece), total, moment))

    def join(a, b):
        n, x, u = a.v
        m, y, v = b.v
        return Box((n + m, x + y, u + v + n * y))

    return scan, join, Box((0, 0, 0))


def select(states):
    def scan(piece, offset, state):
        best = None
        for i, x in enumerate(piece):
            key = x.v * states + state
            if best is None or key < best[0]:
                best = key, offset + i
            state = (state + x.v) % states
        return state, Box(best)

    def join(a, b):
        if a.v is None:
            return b
        if b.v is None or a.v[0] <= b.v[0]:
            return a
        return b

    return scan, join, Box(None)


class Meter:
    """Observe calls without using counts to calculate answers."""

    def __init__(self, factory, base, items, ops, width, states):
        scan, join, identity = ops
        self.inputs = self.joins = 0

        def read(piece, offset, state):
            assert type(piece) is tuple and piece
            self.inputs += len(piece)
            return scan(piece, offset, state)

        def merge(a, b):
            self.joins += 1
            return join(a, b)

        self.index = factory(base, items, read, merge, identity, width=width, states=states)


def snapshot(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is Box
    return pair[0], pair[1].v


def exercise(base, values, ops, width, states, requests, title=None):
    items = tuple(Box(x) for x in values)
    scan, join, identity = ops
    engines = [Meter(factory, base, items, ops, width, states)
               for factory in (lambda cls, *a, **kw: cls(*a, **kw), make)]
    live = list(items)
    saved = []
    for op, *args in requests:
        if op == "replace":
            edits = tuple((i, items[i] if v is None else Box(v)) for i, v in args[0])
            for i, v in edits:
                live[i] = v
            for meter in engines:
                assert meter.index.replace(edits) is None
            continue
        if op == "clear":
            for meter in engines:
                assert meter.index.clear() is None
            continue
        a, b, s = args
        expected = s, identity
        if op == "query":
            if a < b:
                expected = scan(tuple(live[a:b]), a, s)
        elif b <= 128:
            for _ in range(b):
                q, part = scan((live[a],), a, expected[0])
                expected = q, join(expected[1], part)
        else:
            expected = None  # compare very large powers with the reference lift
        for meter in engines:
            got = getattr(meter.index, op)(a, b, s)
            if expected is None:
                expected = got
            assert snapshot(got) == snapshot(expected), (op, args)
            saved.append((got, snapshot(expected)))
    assert all(snapshot(got) == old for got, old in saved)
    if title:
        print(title, "reference then candidate, (scanned items, joins)",
              tuple((m.inputs, m.joins) for m in engines))


def mixed(rng, n, states):
    yield "query", 0, 0, states - 1
    yield "query", 0, n, 0
    yield "repeat", n - 1, 0, states - 1
    for i in range(100):
        state, pos = rng.randrange(states), rng.randrange(n)
        if i in (41, 80):
            yield ("clear",)
        if i % 5 == 0:
            yield "replace", ((pos, 8), (pos, None), (n - 1 - pos, i))
            yield "replace", ()
        if i % 3 == 0:
            yield "repeat", pos, rng.choice((1, 2, 5, 26, 97, (1 << 63) - 1)), state
        if i % 2:
            yield "query", 0, n, 0
        lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        yield "query", lo, hi, state


def scattered(n, width, states):
    for r in range(49):
        if r:
            # Eight active neighborhoods. State boundaries initially stay fixed.
            edits = tuple((p * width + r % 4, states * (r + p))
                          for p in (1, 8, 14, 22, 39, 45, 53, 61))
            yield "replace", edits
        yield "query", 0, n, 0
    # Break a boundary, introduce a new winner, then remove that winner.
    yield "replace", ((width, 1),)
    yield "query", 0, n, 0
    yield "replace", ((n - 1, -200),)
    yield "query", 0, n, 0
    yield "replace", ((n - 1, 4), (n // 2, 2))
    yield "query", 0, n, 0


def cancellation(base):
    # A neutral page can split into two pieces that do not individually vanish.
    def scan(piece, offset, state):
        return state, Box(sum(x.v for x in piece))

    def join(a, b):
        return a if b.v == 0 else b if a.v == 0 else Box(a.v + b.v)

    stream = [("query", 0, 32, 0)]
    for i in range(10):
        stream += [("replace", ((8, i), (15, -i))), ("query", 0, 32, 0)]
    stream += [("replace", ((8, 0),)), ("query", 0, 32, 0)]
    exercise(base, [7] + [0] * 31, (scan, join, Box(0)), 8, 1, stream)


def static_slices(base):
    # First present item, including genuine None results and default states.
    def scan(piece, offset, state):
        return state, next((x for x in piece if x is not None), None)

    items = tuple(Box(i) if i % 5 == 0 else None for i in range(37))
    index = make(base, items, scan, lambda a, b: b if a is None else a, None, width=3)
    live = list(items)
    for edits in ((), ((4, Box(80)), (32, Box(-2))), ((10, None), (20, None)),
                  ((4, None), (4, items[5]), (32, None))):
        index.replace(edits)
        for p, x in edits:
            live[p] = x
        for a in range(len(live) + 1):
            for b in range(a, len(live) + 1):
                q, actual = index.query(a, b)
                assert q == 0 and actual is scan(live[a:b], a, 0)[1]
        assert index.repeat(4, (1 << 63) - 1)[1] is live[4]


def two_extremes(base):
    # The witness needs two adjacent pages. Updates include its own interior.
    def scan(piece, offset, state):
        values = [x.v for x in piece]
        return state, Box((min(values), max(values)))

    def join(a, b):
        lo, hi = min(a.v[0], b.v[0]), max(a.v[1], b.v[1])
        return a if a.v == (lo, hi) else b if b.v == (lo, hi) else Box((lo, hi))

    values = [0] * 70
    values[20], values[28] = -40, 40
    events = [("query", 3, 68, 0)]
    for j in range(1, 13):
        events += [("replace", ((8, j), (67, -j), (55, 3 * j))), ("query", 3, 68, 0)]
    events += [("replace", ((20, 0),)), ("query", 3, 68, 0)]
    exercise(base, values, (scan, join, Box((1000, -1000))), 8, 1, events)


def known_cycle(base):
    # At offset 1 with item 3 the incoming states rotate by one modulo three.
    index = make(base, (Box(0), Box(3)), *ordered(3), states=3)
    for state in range(3):
        for n in (0, 1, 2, 3, 6, 7, 64, (1 << 62) + 1, (1 << 63) - 1):
            total = moment = 0
            for i in range(3):
                terms = (n + 2 - i) // 3
                value = 2 + 7 * ((state + i) % 3)
                total += terms * value
                moment += value * ((i + 1) * terms + 3 * terms * (terms - 1) // 2)
            assert snapshot(index.repeat(1, n, state)) == ((state + n) % 3, (n, total, moment))


def main(base):
    exercise(base, (), ordered(2), 1, 2, [("query", 0, 0, 1), ("replace", ()), ("clear",)])
    for seed in (1, 2):
        rng = Random(seed)
        for states in (1, 7):
            for n, width in ((1, 1), (11, 1), (17, 4), (54, 7), (35, 80)):
                values = [rng.randrange(-9, 10) for _ in range(n)]
                for ops in (ordered(states), select(states)):
                    exercise(base, values, ops, width, states, mixed(rng, n, states))
    cancellation(base)
    static_slices(base)
    two_extremes(base)
    known_cycle(base)
    n, w = 2048, 32
    values = [5] * n
    values[n // 2] = -100
    for states in (1, 5):
        exercise(base, values, select(states), w, states, scattered(n, w, states),
                 "scattered edits with %d states" % states)
    rng = Random(1)
    windows = [("query", *sorted((rng.randrange(n + 1), rng.randrange(n + 1))), 0)
               for _ in range(96)]
    windows.insert(48, ("replace", ((317, 2), (812, -3), (1023, 5))))
    exercise(base, values, ordered(1), w, 1, windows, "overlapping ranges")
    # Nonprojecting joins and continuous state divergence force long repairs.
    adverse = [("query", 0, n, 0)]
    for step in range(1, 9):
        adverse += [("replace", ((0, step),)), ("query", 0, n, 0)]
    exercise(base, [0] * n, ordered(7), w, 7, adverse, "adverse state propagation")
    huge = (1 << 63) - 1
    exercise(base, [1, 3, 6], ordered(31), 1, 31,
             [("repeat", 1, huge, 0), ("repeat", 1, huge, 1), ("replace", ((1, 2),)),
              ("repeat", 1, huge, 0), ("repeat", 1, huge, 0)], "long powers")
    print("Passed ordered, opaque, interleaved, boundary and saved-answer checks.")


if __name__ == "__main__":
    if len(argv) != 2 or not __debug__:
        raise SystemExit("Run check.py with a trusted interval.py path and assertions enabled.")
    spec = spec_from_file_location("reference_interval", argv[1])
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    main(module.Interval)
