"""Run with the trusted interval.py path as the only argument."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random

from candidate import make


class _Box(tuple):
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared opaque values")

    __ne__ = __lt__ = __eq__

    def __bool__(self):
        raise AssertionError("tested opacity for truth")


def _box(value):
    return _Box((value,))


def _decoded(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert pair[1] is None or type(pair[1]) is _Box
    return pair[0], None if pair[1] is None else pair[1][0]


def _trace(base, rng, n, width, states):
    # Empty visible traces use None, including on a nonempty silent piece.
    def scan(piece, offset, s):
        assert type(piece) is tuple and len(piece) > 0
        log = []
        for i, token in enumerate(piece, offset):
            x = token[0]
            if x:
                log.append((s, i, x))
            s = (3 * s + i + x) % states
        return s, _box(tuple(log)) if log else None

    def join(a, b):
        if a is None or b is None:
            return b if a is None else a
        return _box(a[0] + b[0])

    raw = [rng.randrange(6) for _ in range(n)]
    args = (tuple(map(_box, raw)), scan, join, None)
    ref = base(*args, width=width, states=states)
    view = make(base, *args, width=width, states=states)
    saved = []
    for t in range(180):
        if t in (74, 132):
            assert view.clear() is ref.clear() is None
        if n and t % 9 == 0:
            pos = rng.randrange(n)
            indices = [pos, pos] + [rng.randrange(n) for _ in range(t % 7)]
            edits = tuple((i, _box(rng.randrange(6))) for i in indices)
            for i, token in edits:
                raw[i] = token[0]
            assert view.replace(edits) is ref.replace(edits) is None
        state = rng.randrange(states)
        if n and t % 3 == 0:
            i, repeats = rng.randrange(n), rng.randrange(45)
            indices = [i] * repeats
            actual = view.repeat(i, repeats, state)
            baseline = ref.repeat(i, repeats, state)
        else:
            lo, hi = (0, n) if t % 4 == 0 else sorted(
                (rng.randrange(n + 1), rng.randrange(n + 1)))
            indices = range(lo, hi)
            actual = view.query(lo, hi, state)
            baseline = ref.query(lo, hi, state)
        events = []
        s = state
        for i in indices:
            if raw[i] != 0:
                events.append((s, i, raw[i]))
            s = (s * 3 + raw[i] + i) % states
        expected = (s, tuple(events) or None)
        assert _decoded(actual) == expected == _decoded(baseline)
        if t % 11 == 0:
            saved.append((actual, expected))
    assert view.replace(()) is None
    del view, ref
    assert all(_decoded(pair) == value for pair, value in saved)


def _cycles(base):
    # Each edge carries a permutation. Composition order matters.
    moves = ((1, 0, 2), (0, 2, 1), (1, 2, 0))
    unit = (0, 1, 2)
    edges = (1, 2, 3, 4, 5, 2, 7, 6, 8)

    def join(a, b):
        return tuple(b[i] for i in a)

    def scan(data, offset, s):
        result = unit
        for i, graph in enumerate(data, offset):
            result = join(result, moves[(s + i) % 3])
            s = graph[s]
        return s, result

    args = ((edges, edges), scan, join, unit)
    test, control = make(base, *args, states=9), base(*args, states=9)
    for step in range(2):
        if step:
            edges = (7, 4, 3, 8, 0, 7, 5, 1, 6)
            for view in (test, control):
                view.replace(((1, tuple(range(9))), (1, edges)))
        # Independent function composition by repeated squaring on all states.
        levels = [tuple((edges[s], moves[(s + 1) % 3]) for s in range(9))]
        for _ in range(62):
            prev = levels[-1]
            levels.append(tuple((prev[s][0], join(v, prev[s][1])) for s, v in prev))
        for start in range(9):
            for count in (0, 1, 2, 3, 5, 11, (1 << 63) - 1, 10**12 + start):
                out, value = start, unit
                for bit in range(count.bit_length()):
                    if (count >> bit) & 1:
                        out, x = levels[bit][out]
                        value = join(value, x)
                for view in (test, control):
                    got = view.repeat(1, count, start)
                    assert type(got) is tuple and type(got[0]) is int
                    assert type(got[1]) is tuple and all(type(i) is int for i in got[1])
                    assert got == (out, value)


def _moves(base):
    def scan(piece, offset, state):
        return state, tuple((offset + j, t[0]) for j, t in enumerate(piece))

    rows = [_box(i) for i in range(131)]
    view = make(base, tuple(rows), scan, tuple.__add__, (), width=32)
    saved = []
    for t, edits in enumerate(((), (5,), (6,), (5, 7), (4,), (23,), (23,), (23,),
                               (129,), (129,), (129,), (0, 32, 64, 128),
                               (73, 73), (75,), (74,), (4, 129))):
        batch = tuple((i, _box(-100 * t - j)) for j, i in enumerate(edits))
        view.replace(batch)
        for i, item in batch:
            rows[i] = item
        for lo, hi in ((0, 131), (0, 128), (1, 129), (7, 130), (30, 98),
                       (8, 129), (32, 104), (0, 123), (63, 129)):
            answer = view.query(lo, hi)
            want = (0, tuple((i, rows[i][0]) for i in range(lo, hi)))
            assert answer == want
            saved.append((answer, want))
    view.clear()
    del view
    assert all(a == w for a, w in saved)


def _count(factory):
    counts = [0, 0, 0]

    def scan(data, offset, s):
        counts[0] += 1
        counts[1] += len(data)
        return 0, _box((offset, data[0]))

    def first(a, b):
        counts[2] += 1
        return a if a is not None else b

    engine = factory(tuple(range(2048)), scan, first, None, width=64)
    assert _decoded(engine.query(0, 2048)) == (0, (0, 0))
    cold = tuple(counts)
    for pos in (64, 192):
        for change in range(24):
            engine.replace(((pos, -change - 1),))
            assert _decoded(engine.query(0, 2048)) == (0, (0, 0))
    hot = tuple(counts)
    counts[:] = [0, 0, 0]

    sliding = factory(tuple(range(2048)), scan, first, None, width=64)
    for origin in (0, 1024):
        for j in range(64):
            lo = origin + (7 * j) % 240
            hi = origin + 1001 - (11 * j) % 230
            assert _decoded(sliding.query(lo, hi)) == (0, (lo, lo))
    windows = tuple(counts)
    counts[:] = [0, 0, 0]

    def advance(piece, offset, s):
        counts[0] += 1
        counts[1] += len(piece)
        for _ in piece:
            s = (s + 1) % 29
        return s, len(piece)

    def plus(a, b):
        counts[2] += 1
        return a + b

    other = factory((0,), advance, plus, 0, states=29)
    count = (1 << 48) + 7
    for s in range(29):
        assert other.repeat(0, count, s) == ((s + count) % 29, count)
    assert _decoded(engine.query(0, 2048)) == (0, (0, 0))
    return cold, hot, windows, tuple(counts)


def main(path):
    spec = spec_from_file_location("interval_control", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    base = target.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for n, width, states in ((0, 1, 1), (1, 5, 1), (41, 1, 1), (97, 9, 1),
                                 (85, 24, 1), (43, 77, 1), (77, 4, 11), (52, 9, 3)):
            _trace(base, rng, n, width, states)
    _cycles(base)
    _moves(base)
    print("cold, localized including setup, windows, cyclic repeats (scans, items, joins)")
    print("control", _count(base))
    print("candidate", _count(lambda *a, **kw: make(base, *a, **kw)))
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
