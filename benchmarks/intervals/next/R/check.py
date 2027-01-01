"""Check online answers without measuring elapsed time."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from candidate import make


class Opaque:
    """Only test callbacks and the reference may open the payload."""

    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("inspected, compared or modified an opaque object")

    __setattr__ = __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = forbidden


def event(n, x, i, s):
    # A state edge with a signed affine action on a second register.
    if x == 0:
        t = s + 1 if s + 1 < n else min(3, n - 1)
    else:
        t = (s * (x % 4 + 1) + x + 3 * i + 1) % n
    return t, -1 if (s + i + x) % 3 == 0 else 1, 11 * s - 5 * x + 19 * i + 2


class Actions:
    def __init__(self, n):
        self.n = n
        self.unit = Opaque((1, 0))
        self.reset()

    def reset(self):
        self.visits = self.joins = 0

    def scan(self, piece, pos, state):
        assert type(piece) is tuple and piece and type(pos) is type(state) is int
        self.visits += len(piece)
        a, b = 1, 0
        for i, item in enumerate(piece, pos):
            state, m, d = event(self.n, item.payload, i, state)
            a, b = m * a, m * b + d
        return state, Opaque((a, b))

    def join(self, left, right):
        self.joins += 1
        a, b = left.payload
        c, d = right.payload
        return Opaque((c * a, c * b + d))


def compose(p, q):
    _, a, b = p
    state, c, d = q
    return state, c * a, c * b + d


def expected_repeat(n, x, pos, count, start):
    # Independently square complete transition tables on a small state set.
    row = [event(n, x, pos, s) for s in range(n)]
    answer = (start, 1, 0)
    while count:
        if count % 2:
            answer = compose(answer, row[answer[0]])
        count //= 2
        if count:
            row = [compose(t, row[t[0]]) for t in row]
    return answer


def verify(pair, expected):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is Opaque and type(pair[1].payload) is tuple
    actual = pair[0], *pair[1].payload
    assert all(type(x) is int for x in actual) and actual == expected


def mixed(base, seed):
    rng = Random(seed)
    for width, states, size in ((1, 5, 21), (4, 11, 39), (8, 1, 43), (40, 13, 17)):
        rows = [Opaque(rng.randrange(8)) for _ in range(size)]
        ops = Actions(states)
        arguments = (tuple(rows), ops.scan, ops.join, ops.unit)
        options = dict(width=width, states=states)
        engine = make(base, *arguments, **options)
        control = base(*arguments, **options)
        saved = []
        for t in range(120):
            s = rng.randrange(states)
            mode = rng.randrange(10)
            if mode < 4:
                lo, hi = sorted((rng.randrange(size + 1), rng.randrange(size + 1)))
                if mode == 0:
                    lo, hi = 0, size
                answer = (s, 1, 0)
                for i in range(lo, hi):
                    answer = compose(answer, event(states, rows[i].payload, i, answer[0]))
                got = engine.query(lo, hi, s)
                verify(control.query(lo, hi, s), answer)
            elif mode < 7:
                i = rng.randrange(min(4, size))
                k = rng.choice((0, 1, 2, 3, states - 1, states, states + 1,
                                rng.randrange(70), 10**12 + t, (1 << 63) - 1))
                answer = expected_repeat(states, rows[i].payload, i, k, s)
                got = engine.repeat(i, k, s)
                verify(control.repeat(i, k, s), answer)
            elif mode < 9:
                edits = [(rng.randrange(size), Opaque(rng.randrange(8)))
                         for _ in range(rng.randrange(7))]
                if edits:
                    i = edits[0][0]
                    edits.append((i, rows[i] if t % 2 else Opaque(0)))
                for obj in (engine, control):
                    assert obj.replace(tuple(edits)) is None
                for i, x in edits:
                    rows[i] = x
                continue
            else:
                assert engine.clear() is None and control.clear() is None
                continue
            verify(got, answer)
            saved.append((got, answer))
        for reply, answer in saved:
            verify(reply, answer)


def periods(base):
    # Reaching a repeated square need not make all larger powers equal.
    for preperiod in (0, 3):
        pool = tuple(Opaque(i) for i in range(preperiod + 4))

        def canonical(x):
            return x if x < preperiod else preperiod + (x - preperiod) % 4

        def join(a, b):
            return pool[canonical(a.payload + b.payload)]

        def scan(piece, offset, s):
            return s, pool[canonical(len(piece))]

        engine = make(base, (Opaque(1),), scan, join, pool[0])
        for n in ((1 << 63) - 1, 2, 0, 3, 1, 4, 7, 8, 33, 10**12):
            state, answer = engine.repeat(0, n)
            assert state == 0 and answer is pool[canonical(n)]

    def transitions(piece, offset, state):
        for x in piece:
            state = (state * 2 + x.payload) % 7
        return state, None

    rows = tuple(Opaque(i) for i in range(16))
    view = make(base, rows, transitions, lambda a, b: None, None, width=2, states=7)
    for s in range(7):
        assert view.query(0, 16, s) == transitions(rows, 0, s)
    assert view.replace(((3, Opaque(19)),)) is None
    rows = rows[:3] + (Opaque(19),) + rows[4:]
    for s in range(7):
        assert view.query(0, 16, s) == transitions(rows, 0, s)
    assert view.repeat(9, 301, 3) == transitions((rows[9],) * 301, 9, 3)


def merging_paths(base):
    # Long tails enter different phases of the same five-state loop.
    def scan(piece, offset, state):
        log = []
        for i, item in enumerate(piece, offset):
            log.append((i, state, item.payload))
            state = state - 1 if state >= 5 else (state + 1) % 5
        return state, tuple(log)

    rows = tuple(Opaque(i) for i in range(140))
    engine = make(base, rows, scan, lambda a, b: a + b, (), states=37)

    def literal(index, count, state):
        log = []
        for _ in range(count):
            state, term = scan((rows[index],), index, state)
            log.extend(term)
        return state, tuple(log)

    for s, n in ((36, 16), (0, 37), (12, 77), (36, 98)):
        assert engine.repeat(1, n, s) == literal(1, n, s)
    for s in range(37):
        for n in (1, 2, 3, 4, 5, 6, 17, 35, 46):
            assert engine.repeat(1, n, s) == literal(1, n, s)
    for index in range(len(rows)):
        assert engine.repeat(index, 2, 7) == literal(index, 2, 7)
    assert engine.repeat(1, 88, 36) == literal(1, 88, 36)


def small_graphs(base):
    for edges in product(range(3), repeat=3):
        def scan(piece, offset, state):
            assert len(piece) == 1 and offset == 0
            return edges[state], bytes([state])

        view = make(base, (Opaque(None),), scan, bytes.__add__, b"", states=3)
        for first in range(3):
            for length in (17, 0, 1, 3, 2, 4, 8, 9, 11, 12, 13, 25):
                state, trace = first, bytearray()
                for _ in range(length):
                    trace.append(state)
                    state = edges[state]
                answer = view.repeat(0, length, first)
                assert type(answer) is tuple and type(answer[0]) is int
                assert type(answer[1]) is bytes and answer == (state, bytes(trace))


def measurements(build):
    actions = Actions(32)
    view = build((Opaque(0),), actions.scan, actions.join, actions.unit, states=32)
    count = (1 << 61) - 1
    for state in range(32):
        expected = expected_repeat(32, 0, 0, count, state)
        verify(view.repeat(0, count, state), expected)
        if not state:
            cold = actions.visits, actions.joins
    all_states = actions.visits, actions.joins

    actions = Actions(1)
    view = build((Opaque(1),), actions.scan, actions.join, actions.unit)
    rng = Random(2)
    sizes = [(1 << 59) + rng.getrandbits(59) for _ in range(160)]
    assert len(set(sizes)) == len(sizes)
    for count in sizes:
        verify(view.repeat(0, count), (0, 1, -3 * count))
    variable = actions.visits, actions.joins

    def least(piece, offset, state):
        actions.visits += len(piece)
        return state, min(piece, key=lambda x: x.payload)

    def earlier(a, b):
        actions.joins += 1
        return a if a.payload <= b.payload else b

    view = build(tuple(Opaque(i) for i in range(512)), least, earlier, Opaque(9999), width=8)
    for pos in (None, 1, 3):
        if pos is not None:
            view.replace(((pos, Opaque(900)),))
        actions.reset()
        assert view.query(0, 512)[1].payload == 0
    edit = actions.visits, actions.joins

    # Long ranges alternate states that never meet. Vary the end to avoid
    # testing a cache of identical requests.
    def separate(piece, offset, state):
        actions.visits += len(piece)
        return state, Opaque(len(piece) * (1 + state))

    def plus(a, b):
        actions.joins += 1
        return Opaque(a.payload + b.payload)

    actions.reset()
    view = build((Opaque(1),) * 1024, separate, plus, Opaque(0), width=16, states=2)
    for j in range(20):
        s, value = view.query(0, 1024 - j, j % 2)
        assert s == j % 2 and value.payload == (1 + s) * (1024 - j)
    alternating = actions.visits, actions.joins

    actions.reset()
    view = build((Opaque(1),) * 2048, separate, plus, Opaque(0), width=16)
    for lo in range(0, 2048, 256):
        assert view.query(lo, lo + 96)[1].payload == 96
    disjoint = actions.visits, actions.joins

    # More live states than the per-node reserve. Each answer is distinct.
    actions.reset()
    view = build((Opaque(1),) * 512, separate, plus, Opaque(0), width=4, states=40)
    for size in (512, 511):
        for state in range(40):
            s, value = view.query(0, size, state)
            assert s == state and value.payload == size * (state + 1)
    crowded = actions.visits, actions.joins
    return cold, all_states, variable, edit, alternating, disjoint, crowded


def main(path):
    spec = spec_from_file_location("interval_reference", path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    base = source.Interval
    for seed in (1, 2):
        mixed(base, seed)
    periods(base)
    merging_paths(base)
    small_graphs(base)
    ops = Actions(1)
    empty = make(base, (), ops.scan, ops.join, ops.unit)
    assert empty.query(0, 0)[1] is ops.unit
    print("Each pair counts scanned items and joins")
    print("             cold / all starts / variable / edit / alternating / disjoint / crowded")
    print("Interval   ", measurements(base))
    print("Candidate  ", measurements(lambda *a, **kw: make(base, *a, **kw)))
    print("All checks passed.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -B check.py PATH_TO_INTERVAL_PY")
    main(sys.argv[1])
