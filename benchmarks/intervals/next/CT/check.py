"""Run with the trusted interval.py path as the sole argument."""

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
        raise AssertionError("the evaluator may only pass this value through")

    __setattr__ = __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = forbidden


def exercise(base, n, width, states, rng):
    raw = [rng.randrange(10) for _ in range(n)]
    source = tuple(Opaque(v) for v in raw)
    empty = Opaque(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        seen = []
        for i, item in enumerate(piece, offset):
            seen.append((i, state, item.value))
            state = (2 * state + item.value + i) % states
        return state, Opaque(tuple(seen))

    def join(a, b):
        return Opaque(a.value + b.value)

    fresh = make(base, source, scan, join, empty, width=width, states=states)
    original = base(source, scan, join, empty, width=width, states=states)
    saved = []

    def verify(start, indices, incoming, copies=None):
        state, trace = incoming, []
        for pos in indices:
            trace.append((pos, state, raw[pos]))
            state = (state * 2 + raw[pos] + pos) % states
        expected = state, tuple(trace)
        for engine in (original, fresh):
            if copies is None:
                result = engine.query(start, start + len(trace), incoming)
            else:
                result = engine.repeat(start, copies, incoming)
            assert type(result) is tuple and len(result) == 2 and type(result[0]) is int
            assert type(result[1]) is Opaque and (result[0], result[1].value) == expected
            if not trace:
                assert result[1] is empty
            if engine is fresh:
                saved.append((result, expected))

    def replace(changes):
        updates = tuple((i, Opaque(v)) for i, v in changes)
        for engine in (fresh, original):
            assert engine.replace(updates) is None
        for i, v in changes:
            raw[i] = v

    if n <= 17:
        for lo in range(n + 1):
            for hi in range(lo, n + 1):
                for q in range(states):
                    verify(lo, range(lo, hi), q)
    if n:
        for pos in (0, n // 2, n - 1):
            for v in range(5):
                replace(((pos, 8), (pos, v)))
                verify(0, range(n), 0)
                verify(pos, [pos] * v, 0, v)
        for t in range(180):
            if t % 53 == 0:
                assert fresh.clear() is original.clear() is None
            for _ in range(rng.randrange(3) if t % 4 == 0 else 0):
                replace([(rng.randrange(n), rng.randrange(10))
                         for _ in range(rng.randrange(7))])
            q = rng.randrange(states)
            if t % 3:
                lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                verify(lo, range(lo, hi), q)
            else:
                pos, count = rng.randrange(n), rng.randrange(45)
                verify(pos, [pos] * count, q, count)
        replace(())
        verify(0, range(n), 0)
    assert fresh.clear() is None
    del fresh, original
    for pair, expected in saved:
        assert (pair[0], pair[1].value) == expected


def phase_tests(base):
    def scan(piece, offset, q):
        assert piece == (None,) and offset == 0
        return (q + 1 if q < 12 else 2), (q,)

    def join(a, b):
        return a + b

    engine = make(base, (None,), scan, join, (), states=13)
    for n in (3, 8, 13, 29, 7, 51, 2, 11, 36):
        for state in (0, 5, 1, 12, 6, 8, 10, 2, 7, 11):
            q, path = state, []
            for _ in range(n):
                path.append(q)
                q = q + 1 if q < 12 else 2
            assert engine.repeat(0, n, state) == (q, tuple(path))


def substitutions(base):
    # Order-sensitive finite functions. None is both a legal value and the
    # two-sided identity; some whole intervals really return None.
    def join(f, g):
        if f is None:
            return g
        if g is None:
            return f
        return tuple(g[j] for j in f)

    def scan(piece, offset, q):
        fn = None
        for i, code in enumerate(piece, offset):
            if code:
                shift = (i + q) % 5
                step = tuple((x * code + shift) % 5 for x in range(5))
                fn = join(fn, step)
            q = (q * 3 + code + i) % 17
        return q, fn

    args = ((0,) * 73, scan, join, None)
    a = make(base, *args, width=4, states=17)
    b = base(*args, width=4, states=17)
    for t in range(18):
        pos = (t // 6) * 31 + 3
        edits = ((pos, 9), (pos, t % 5))
        assert a.replace(edits) is b.replace(edits) is None
        for q in (0, 3, 0, 12):
            assert a.query(2, 72, q) == b.query(2, 72, q)
            for n in (0, 1, 73, (1 << 61) - t):
                assert a.repeat(pos, n, q) == b.repeat(pos, n, q)


def audit(base, case, candidate):
    # Counts are observations only. The engine never receives a counter.
    work = [0, 0, 0]
    repeating = case in ("orbit", "rotation")
    items = (2,) if repeating else tuple(range(2048))

    def scan(part, offset, state):
        work[0] += 1
        work[1] += len(part)
        if repeating:
            assert offset == 0 and len(part) == 1
            return (state + 1 if state < 22 else 4), state + part[0]
        return state, sum(part)

    def join(a, b):
        work[2] += 1
        return a + b

    args = (items, scan, join, 0)
    states = 23 if repeating else 7 if case == "many" else 1
    opts = dict(width=32, states=states)
    view = make(base, *args, **opts) if candidate else base(*args, **opts)
    results = []
    if repeating:
        count = (1 << 63) - 1
        if case == "orbit":
            result = view.repeat(0, count)
            turns, rest = divmod(count - 4, 19)
            assert result == (4 + rest, count * 2 + 6 + turns * sum(range(4, 23))
                              + sum(range(4, 4 + rest)))
            results.append(result)
        else:
            # Five starts rotate through a budget of four paths.
            for i in range(25):
                results.append(view.repeat(0, 4097 + i, 4 + i % 5))
    elif case == "shifts":
        for pos in (73, 1834, 673):
            for k in range(10):
                view.replace(((pos, -1 - k),))
                results.append(view.query(0, len(items)))
    elif case == "pairs":
        for t in range(15):
            for k in range(2):
                view.replace((((577 * t + 15) % len(items), -1 - k),))
                results.append(view.query(0, len(items)))
    elif case == "many":
        for i in range(32):
            results.append(view.query(i, len(items) - i, i % states))
    elif case == "churn":
        for i in range(10):
            view.replace(((117 * i, -1 - i),))
            results.append(view.query(0, len(items)))
            results.append(view.query(3 * 32, 60 * 32))
            results.append(view.query(2 * 32, 61 * 32))
    else:
        for i in range(32):
            for gap in (2, 8, 15):
                results.append(view.query(i * 32, (33 + (i + gap) % 32) * 32))
    return results, tuple(work)


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    phase_tests(base)
    substitutions(base)
    for seed in (1, 2):
        rng = Random(seed)
        for n, width in ((0, 1), (1, 9), (13, 1), (17, 3), (73, 7), (127, 16)):
            for states in (1, 5):
                exercise(base, n, width, states, rng)
    print("case, calls, base and candidate (scans, items, joins)")
    for case in ("shifts", "crossings", "orbit", "rotation", "churn", "many", "pairs"):
        expected, before = audit(base, case, False)
        got, after = audit(base, case, True)
        assert got == expected
        print(case, len(got), before, after)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
