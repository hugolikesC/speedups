"""Run python3 -B check.py /path/to/interval.py with the reviewed source."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, key, value):
        raise AssertionError("mutation")

    def __eq__(self, other):
        raise AssertionError("comparison")

    def __bool__(self):
        raise AssertionError("truth test")

    __lt__ = __eq__


class Scanner(Opaque):
    def __call__(self, piece, offset, state):
        assert type(piece) is tuple and piece
        log = []
        for pos, item in enumerate(piece, offset):
            code = item.value
            if code:
                log.append((pos, state, code))
            state = (3 * state + pos + code) % self.value
        return state, Opaque(tuple(log)) if log else None


def concatenate(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return Opaque(a.value + b.value)


def verify(pair, expected):
    assert type(pair) is tuple and len(pair) == 2
    state, log = pair
    assert type(state) is int and state == expected[0]
    if expected[1]:
        assert type(log) is Opaque and type(log.value) is tuple
        assert log.value == expected[1]
    else:
        assert log is None


def exercise(base, rng, n, width, states):
    data = [Opaque(rng.randrange(7)) for _ in range(n)]
    args = (tuple(data), Scanner(states), concatenate, None)
    engines = (make(base, *args, width=width, states=states),
               base(*args, width=width, states=states))
    saved = []

    def request(op, a, b, start=0):
        state = start
        log = []
        for p in (range(a, b) if op == "query" else (a,) * b):
            x = data[p].value
            if x:
                log.append((p, state, x))
            state = (state * 3 + p + x) % states
        expected = state, tuple(log)
        for engine in engines:
            result = getattr(engine, op)(a, b, start)
            verify(result, expected)
            saved.append((result, expected))

    def edit(changes):
        for engine in engines:
            assert engine.replace(changes) is None
        for pos, value in changes:
            data[pos] = value

    request("query", n, n, states - 1)
    request("query", 0, n)
    edit(())
    if n:
        # Several crossings of the same internal split with changing edges.
        for i in range(min(12, n // 2)):
            request("query", i, n - i // 2)
        for p in (0, n - 1, n // 2):
            for count in (0, 1, 2, 7, 8, 15, 57, 9, 57):
                request("repeat", p, count, states - 1)
            edit(((p, data[p]), (p, Opaque(3)), (p, Opaque(0))))
            request("query", 0, n, states - 1)
            request("repeat", p, 57, states - 1)
        for _ in range(160):
            mode = rng.randrange(12)
            if mode < 6:
                a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                request("query", a, b, rng.randrange(states))
            elif mode < 9:
                request("repeat", rng.randrange(n), rng.randrange(100), rng.randrange(states))
            elif mode < 11:
                edit(tuple((rng.randrange(n), Opaque(rng.randrange(7)))
                           for _ in range(rng.randrange(8))))
            else:
                for engine in engines:
                    assert engine.clear() is None
        # Adverse: almost all blocks change before every whole-range read.
        for _ in range(4):
            edit(tuple((p, Opaque(rng.randrange(4))) for p in range(n)))
            request("query", 0, n)
        edit(tuple((p, Opaque(0)) for p in range(n)))
        request("query", 0, n, states - 1)
    for engine in engines:
        assert engine.clear() is None
    del engine, engines
    for answer, expected in saved:
        verify(answer, expected)


def long_walks(base):
    # Compact contributions. The step cost includes the original position.
    def advance(piece, offset, state):
        total = 0
        for i, jump in enumerate(piece, offset):
            total += state + i
            state = (state + jump) % 31
        return state, total

    items = (0, 0, 1)
    engines = (make(base, items, advance, add, 0, states=31),
               base(items, advance, add, 0, states=31))
    saved = []
    for count in (1 << 62, 8, 24, 31, (1 << 63) - 1, 147, 1 << 62):
        laps, rest = divmod(count, 31)
        expected = rest, 2 * count + 465 * laps + rest * (rest - 1) // 2
        for engine in engines:
            got = engine.repeat(2, count)
            assert got == expected and type(got) is tuple and all(type(x) is int for x in got)
            saved.append((got, expected))
    for engine in engines:
        assert engine.replace(((2, 1), (2, 0))) is None
        assert engine.repeat(2, 10**15, 9) == (9, 11 * 10**15)
        assert engine.clear() is None
    assert all(got == expected for got, expected in saved)


def clipped_ranges(base):
    def scan(piece, offset, state):
        return state, sum(piece)

    data = list(range(59))
    engine = make(base, tuple(data), scan, add, 0, width=3)
    for changes in ((), ((58, 7),), ((20, 3), (20, 8)), ((0, -1), (40, 12))):
        assert engine.replace(changes) is None
        for p, v in changes:
            data[p] = v
        for a in range(len(data) + 1):
            for b in range(a, len(data) + 1):
                assert engine.query(a, b) == (0, sum(data[a:b]))


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    for seed in (1, 2):
        rng = Random(seed)
        for n, width in ((0, 1), (1, 1), (57, 1), (97, 5), (128, 8), (65, 128)):
            for states in (1, 3, 15, 17):
                exercise(module.Interval, rng, n, width, states)
    long_walks(module.Interval)
    clipped_ranges(module.Interval)
    print("Differential interval checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
