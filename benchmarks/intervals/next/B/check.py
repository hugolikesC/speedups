"""Run with python3 -B check.py path/to/interval.py after reviewing the reference."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque operation")

    __eq__ = __lt__ = __bool__ = __iter__ = __getitem__ = __repr__ = forbidden
    __setattr__ = __delattr__ = forbidden


def pair(answer):
    assert type(answer) is tuple and len(answer) == 2
    assert type(answer[0]) is int
    return answer


def mixed(factories, rng, n, width, states):
    initial = tuple(Opaque(rng.randrange(8)) for _ in range(n))
    data = list(initial)
    empty = Opaque(())

    def scan(piece, pos, q):
        assert type(piece) is tuple and piece
        rows = []
        for i, x in enumerate(piece, pos):
            rows.append((i, x.value, q))
            q = (3 * q + x.value + i) % states
        return q, Opaque(tuple(rows))

    def join(a, b):
        return Opaque(a.value + b.value)

    engines = [f(initial, scan, join, empty, width=width, states=states) for f in factories]
    saved = []

    def ask(method, i, j, q):
        indices = range(i, j) if method == "query" else (i,) * j
        rows, end = [], q
        for k in indices:
            rows.append((k, data[k].value, end))
            end = (3 * end + data[k].value + k) % states
        expected = end, tuple(rows)
        for engine in engines:
            out = pair(getattr(engine, method)(i, j, q))
            assert type(out[1]) is Opaque and (out[0], out[1].value) == expected
            if not indices:
                assert out[1] is empty
            saved.append((out, expected))

    for step in range(90):
        if step % 17 == 0:
            for engine in engines:
                assert engine.clear() is None
        if n and step % 3:
            edits = tuple((rng.randrange(n), Opaque(rng.randrange(9)))
                          for _ in range(rng.randrange(7)))
            if edits:
                i = edits[0][0]
                edits += ((i, data[i]), (i, Opaque(-step)))
            for engine in engines:
                assert engine.replace(edits) is None
            for i, x in edits:
                data[i] = x
        q = rng.randrange(states)
        lo = rng.randrange(n + 1)
        ask("query", lo, rng.randrange(lo, n + 1), q)
        if n:
            ask("repeat", rng.randrange(n), rng.randrange(14), q)
        if step % 3 != 2:
            ask("query", 0, n, q)
    for answer, expected in saved:
        assert (answer[0], answer[1].value) == expected


def large_powers(factories):
    def scan(piece, offset, q):
        cost = 0
        for i, x in enumerate(piece, offset):
            cost += (x + i) * (q + 1)
            q = (q + 1) % 7
        return q, cost

    for factory in factories:
        data = tuple(range(-15, 10))
        engine = factory(data, scan, int.__add__, 0, states=7)
        for i, x in enumerate(data):
            for count in (0, 1, 2, 93, 2**63 - 1, 2**63 - 1):
                q = i % 7
                turns, extra = divmod(count, 7)
                weight = 28 * turns + sum((q + j) % 7 + 1 for j in range(extra))
                answer = pair(engine.repeat(i, count, q))
                assert type(answer[1]) is int
                assert answer == ((q + count) % 7, weight * (x + i))
        engine.replace(((3, -8), (3, 7)))
        assert engine.repeat(3, 700, 4) == (4, 28000)


def diagnostic(factory, selection):
    # Count callback work only. Instrumentation never influences the replies.
    counts = [0, 0]
    initial = tuple(Opaque(int(i % 8 == 0)) for i in range(2048))
    empty = None if selection else Opaque(0)

    def scan(piece, offset, q):
        counts[0] += len(piece)
        if selection:
            return 0, next((x for x in piece if x.value), None)
        return 0, Opaque(sum(x.value for x in piece))

    def join(a, b):
        counts[1] += 1
        if selection:
            return b if a is None else a
        return Opaque(a.value + b.value)

    engine = factory(initial, scan, join, empty, width=8)
    original = engine.query(0, 2048)
    cold = tuple(counts)
    engine.replace(((2047, Opaque(0)),))
    engine.query(0, 2048)
    prepared = tuple(counts)
    counts[:] = [0, 0]
    edits = tuple((8 * block + j, Opaque(value)) for block in range(1, 256, 32)
                  for j, value in ((0, 0), (1, 0), (0, 2)))
    engine.replace(edits[:12])
    engine.replace(edits[12:])
    reply = pair(engine.query(0, 2048))
    assert reply[1].value == (1 if selection else 264)
    assert original[1].value == (1 if selection else 256)
    result = cold, prepared, tuple(counts)
    if selection:
        engine.replace(tuple((i, Opaque(0)) for i in range(0, 2048, 8)))
        assert engine.query(0, 2048)[1] is None
        last = Opaque(1)
        engine.replace(((2047, last),))
        assert engine.query(0, 2048)[1] is last
        assert original[1] is initial[0]
    return result


def scattered(factory):
    counts = [0, 0]

    def scan(piece, pos, state):
        counts[0] += len(piece)
        return 0, sum(piece)

    def join(a, b):
        counts[1] += 1
        return a + b

    engine = factory((0,) * 512, scan, join, 0, width=8)
    starts = range(0, 512, 32)
    for x in starts:
        assert engine.query(x + 3, x + 27) == (0, 0)
    counts[:] = [0, 0]
    # A nearby edit in each first block. Only four edits enter any queried range.
    engine.replace(tuple((x + 2, 1) for x in starts) +
                   tuple((x + 11, 2) for x in starts[::4]))
    for x in starts:
        assert engine.query(x + 3, x + 27) == (0, 0 if x % 128 else 2)
    return tuple(counts)


def main(path):
    base = load("trusted_interval", path).Interval
    make = load("candidate", Path(__file__).with_name("candidate.py")).make

    def candidate(*args, **kwargs):
        return make(base, *args, **kwargs)

    factories = base, candidate
    for seed in (1, 2):
        rng = Random(seed)
        for states in (1, 5):
            for n, w in ((0, 1), (1, 1), (7, 2), (9, 32), (16, 1),
                         (29, 3), (61, 7), (96, 4)):
                mixed(factories, rng, n, w, states)
    large_powers(factories)
    print("Passed ordered traces, arbitrary edits, powers, clear and saved replies.")
    print("Pairs of scanned positions and joins, cold, cumulative setup, then repair")
    for selection in (True, False):
        for factory in factories:
            print("selector" if selection else "fresh sum", factory.__name__,
                  diagnostic(factory, selection))
    for factory in factories:
        print("partial ranges after edits", factory.__name__, scattered(factory))


if __name__ == "__main__":
    main(sys.argv[1])
