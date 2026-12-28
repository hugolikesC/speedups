"""Run with python3 -B check.py /path/to/interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque operation")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = forbidden


def _trace_test(base, seed, n, width, states):
    pick = Random(seed).randrange
    objects = tuple(Opaque(i) for i in range(7))
    data = tuple(objects[pick(7)] for _ in range(n))
    live = list(data)
    empty = Opaque(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for pos, item in enumerate(piece, offset):
            trace.append((pos, state, item.value))
            state = (2 * state + item.value - pos) % states
        return state, Opaque(tuple(trace))

    def join(a, b):
        return Opaque(a.value + b.value)

    engine = make(base, data, scan, join, empty, width=width, states=states)
    fixed = make(base, data, scan, join, empty, width=width, states=states)
    saved = []

    def verify(got, expected):
        assert type(got) is tuple and len(got) == 2
        state, trace = got
        assert type(state) is int and type(trace) is Opaque
        assert state == expected[0] and trace.value == expected[1]
        saved.append((got, expected))

    def literal(seq, indices, state):
        records = []
        for i in indices:
            x = seq[i].value
            records.append((i, state, x))
            state = (2 * state + x - i) % states
        return state, tuple(records)

    for j in range(180):
        if n and j % 11 == 7:
            i = pick(n)
            edits = ((i, objects[1]), (pick(n), objects[2]), (i, objects[3]))
            assert engine.replace(edits) is None
            for pos, item in edits:
                live[pos] = item
        if j in (48, 130):
            assert engine.clear() is None
        if j == 60:
            assert engine.replace(()) is None
        s = pick(states)
        lo = pick(n+1)
        hi = lo + pick(n-lo+1)
        if j % 5 == 0:
            lo, hi = 0, n
        verify(engine.query(lo, hi, s), literal(live, range(lo, hi), s))
        verify(fixed.query(lo, hi, s), literal(data, range(lo, hi), s))
        if n:
            i, count = pick(n), pick(49)
            verify(engine.repeat(i, count, s), literal(live, [i]*count, s))
    del engine, fixed
    for got, (state, values) in saved:
        assert got[0] == state and got[1].value == values


def _long_runs(base):
    # Offset-dependent weights and ordered first/last states. Empty identity None.
    def scan(piece, offset, s):
        total, first = 0, s
        for i, x in enumerate(piece, offset):
            total += (i+1)*x + s
            last, s = s, (s+1) % 3
        return s, (total, first, last)

    def join(a, b):
        if a is None or b is None:
            return b if a is None else a
        return a[0] + b[0], a[1], b[2]

    v = make(base, (7, -5), scan, join, None, states=3)
    for x in (-5, 9, 0):
        assert v.replace(((1, 14), (1, x))) is None
        for s in range(3):
            for n in (0, 1, 2, 127, 2**62, 2**63-1, 2**62+1):
                cycles, r = divmod(n, 3)
                total = 2*x*n + 3*cycles + sum((s+i) % 3 for i in range(r))
                answer = (total, s, (s+n-1) % 3) if n else None
                got = v.repeat(1, n, s)
                assert got == ((s+n) % 3, answer)
                assert type(got) is tuple and type(got[0]) is int
                if n:
                    assert type(got[1]) is tuple and all(type(y) is int for y in got[1])


def _boundaries(base):
    # Each word retains absolute positions and entering states. Prime every
    # possible split, revise around it, then visit every range again.
    data = list(range(17))

    def scan(piece, offset, state):
        result = ""
        for i, x in enumerate(piece, offset):
            result += f"({i},{state},{x})"
            state = (x + i + state) % 3
        return state, result

    v = make(base, tuple(data), scan, lambda x, y: x + y, "", width=3, states=3)
    for edits in ((), ((8, 41),), ((7, 11), (7, 9)), ((0, -9), (16, 5)),
                  tuple((i, -i) for i in range(17))):
        assert v.replace(edits) is None
        for i, value in edits:
            data[i] = value
        for lo in range(18):
            for hi in range(lo, 18):
                for state in range(3):
                    expected = scan(tuple(data[lo:hi]), lo, state) if lo < hi else (state, "")
                    assert v.query(lo, hi, state) == expected


def _profile(base, candidate, states, queries):
    # Test-only counters. The answers are independent of the counts.
    counts = [0, 0, 0]
    data = tuple(i % 11 for i in range(4096))

    def scan(piece, offset, s):
        counts[0] += len(piece)
        counts[1] += 1
        total = 0
        for i, item in enumerate(piece, offset):
            total += item * (s + 1) - i
            s = (s + item + i) % states
        return s, total

    def join(a, b):
        counts[2] += 1
        return a + b

    if candidate:
        v = make(base, data, scan, join, 0, width=64, states=states)
    else:
        v = base(data, scan, join, 0, width=64, states=states)
    answers = tuple(v.query(*q) for q in queries)
    return answers, tuple(counts)


def main(path):
    spec = spec_from_file_location("interval_control", path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = mod.Interval
    for seed in (1, 2):
        for args in ((0, 1, 1), (1, 10, 3), (53, 1, 1), (88, 12, 1),
                     (63, 4, 5), (87, 15, 8), (32, 2, 37)):
            _trace_test(base, seed, *args)
    _long_runs(base)
    _boundaries(base)
    for states in (1, 3):
        stream = tuple((105+i, 3450+(i*17 % 181), i % states) for i in range(192))
        grid = tuple((305+3*i, 3100+7*j, (i+j) % states)
                     for i in range(18) for j in range(16))
        for queries in (stream, grid, stream[:1]):
            expected, before = _profile(base, False, states, queries)
            actual, after = _profile(base, True, states, queries)
            assert actual == expected
            print(states, "states,", len(queries), "queries. Items, scans, joins",
                  before, "vs", after)
    print("All checks passed.")


if __name__ == "__main__":
    main(argv[1])
