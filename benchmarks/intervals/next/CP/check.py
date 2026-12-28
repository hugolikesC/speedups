"""Run python3 -B check.py path/to/interval.py for untimed comparisons."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, name, value):
        raise AssertionError("mutation")

    def __eq__(self, other):
        raise AssertionError("comparison")


def inspect_pair(pair, expected):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is Opaque and (pair[0], pair[1].value) == expected


def exercise(base, seed, n, width, states):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    rows = [Opaque(pick(9) - 4) for _ in range(n)]
    initial = tuple(rows)
    identity = Opaque(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        word = []
        for i, item in enumerate(piece, offset):
            word.append((i, item.value, state))
            state = (state * (2 + item.value) + i + item.value) % states
        return state, Opaque(tuple(word))

    def join(a, b):
        return Opaque(a.value + b.value)

    engine = make(base, initial, scan, join, identity, width=width, states=states)
    other = make(base, initial, scan, join, identity, width=width, states=states)
    saved = []

    def call(lo, hi, start=0, repeat=False):
        positions = [lo] * hi if repeat else range(lo, hi)
        values = []
        state = start
        for pos in positions:
            v = rows[pos].value
            values.append((pos, v, state))
            state = (2 * state + pos + (state + 1) * v) % states
        result = (engine.repeat if repeat else engine.query)(lo, hi, start)
        expected = state, tuple(values)
        inspect_pair(result, expected)
        if not values:
            assert result[1] is identity
        if len(saved) < 5:
            saved.append((result, expected))

    initial_answer = scan(initial, 0, 0)[1].value if n else ()
    call(0, n)
    if n < 18:
        for start in range(states):
            for hi in range(n + 1):
                for lo in range(hi + 1):
                    call(lo, hi, start)
    for turn in range(96):
        if turn in (29, 68):
            assert engine.clear() is None
        if n and turn % 9 == 0:
            pos = pick(n)
            call(pos, 17, 0, True)
            patch = [(pos, Opaque(8)), (pos, rows[pos])]
            for _ in range(n if turn == 45 else pick(5)):
                patch.append((pick(n), Opaque(pick(11))))
            patch.append((pos, Opaque(-9)))
            assert engine.replace(tuple(patch)) is None
            for i, item in patch:
                rows[i] = item
            call(pos, 17, 0, True)
            call(0, n)
        if n and turn % 4 == 0:
            call(pick(n), pick(97), pick(states), True)
        lo = pick(n + 1)
        hi = lo + pick(n + 1 - lo)
        call(lo, hi, pick(states))
        call(pick(n // 3 + 1), n - pick(n // 3 + 1), pick(states))
    assert engine.replace(()) is None
    original = other.query(0, n)
    assert original[1].value == initial_answer
    del engine, other
    for answer, expected in saved:
        inspect_pair(answer, expected)


def large_counts(base):
    # Keep a length and the first and last three symbols of a word.
    def scan(piece, offset, state):
        assert type(piece) is tuple and len(piece) == 1
        word = ((offset, state, piece[0].value),)
        return (state + offset + piece[0].value) % 7, Opaque((1, word, word))

    def join(a, b):
        n, p, q = a.value
        m, u, v = b.value
        return Opaque((n + m, (p + u)[:3], (q + v)[-3:]))

    engine = make(base, (Opaque(1), Opaque(2)), scan, join, Opaque((0, (), ())), states=7)
    for value in (2, 6, 13):
        assert engine.replace(((1, Opaque(value)),)) is None
        for count in (0, 1, 15, 16, 17, 255, 256, 10**12, 2**62, 2**63 - 1):
            for state in (0, 3):
                def event(i):
                    return 1, (state + (value + 1) * i) % 7, value
                first = tuple(event(i) for i in range(min(3, count)))
                last = tuple(event(i) for i in range(max(0, count - 3), count))
                expected = event(count)[1], (count, first, last)
                inspect_pair(engine.repeat(1, count, state), expected)
                inspect_pair(engine.repeat(1, count, state), expected)


def counts(base, ranges, candidate):
    # Measure callback inputs and joins only. Include setup and cold calls.
    totals = [0, 0, 0]

    def scan(piece, offset, state):
        totals[0] += len(piece)
        totals[1] += 1
        return state, sum(piece)

    def join(a, b):
        totals[2] += 1
        return a + b

    items = tuple(range(4096))
    args = (items, scan, join, 0)
    index = make(base, *args) if candidate else base(*args)
    for lo, hi in ranges:
        assert index.query(lo, hi) == (0, (hi - lo) * (lo + hi - 1) // 2)
    return tuple(totals)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, width in ((0, 1), (1, 3), (14, 1), (17, 9), (83, 7), (235, 24)):
            for states in (1, 5):
                exercise(base, seed, n, width, states)
    large_counts(base)
    print("Differential checks passed. Counts are input positions, scans, joins.")
    shared = [(293 + 5 * i, 3935 - 3 * j) for i in range(16) for j in range(16)]
    disjoint = [(0, 1800), (2100, 4096)]
    adverse = [(0, 4096), (1, 4095)]
    for name, ranges in (("overlap", shared), ("disjoint", disjoint), ("inward", adverse)):
        print(name, len(ranges), "queries",
              "base", counts(base, ranges, False), "candidate", counts(base, ranges, True))


if __name__ == "__main__":
    main(argv[1])
