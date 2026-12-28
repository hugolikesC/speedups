"""Check two trusted modules against a label printer schedule oracle."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def forbidden(self, other=None):
        raise AssertionError("opaque comparison or truth test")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __bool__ = forbidden


EMPTY = Opaque((0, 0, 0, None, None))


def join(a, b):
    # Every job on the right finishes later by the full duration of the left.
    if not a[0]:
        return b
    if not b[0]:
        return a
    return Opaque((a[0] + b[0], a[1] + b[1], a[2] + b[2] + a[1] * b[0], a[3], b[4]))


def scanner(color):
    def scan(piece, offset, state):
        assert type(piece) is tuple and len(piece) > 0
        total = EMPTY
        for i, (units, advance) in enumerate(piece, offset):
            if units:
                tick = units + state % 2
                mark = (i, state, units)
                total = join(total, Opaque((1, tick, tick, mark, mark)))
            if not color or advance == -1:
                state = 0
            else:
                state += advance
                if state >= 23:
                    state -= 20
        return state, total
    return scan


def oracle(items, color, state, positions):
    # Replay completion times directly without using scan or join.
    elapsed = cumulative = 0
    printed = []
    for i in positions:
        size, step = items[i]
        if size:
            printed.append((i, state, size))
            elapsed += size + (state & 1)
            cumulative += elapsed
        if color and step >= 0:
            for _ in range(step):
                state = 3 if state == 22 else state + 1
        else:
            state = 0
    if not printed:
        return state, (0, 0, 0, None, None)
    return state, (len(printed), elapsed, cumulative, printed[0], printed[-1])


def long_run(items, index, count, state):
    # Unit advance alternates parity even at the wrap from 22 to 3.
    size, step = items[index]
    assert step == 1 and count > 23
    last = 3 + (state + count - 4) % 20
    end = 3 + (state + count - 3) % 20
    if not size:
        return end, (0, 0, 0, None, None)
    odd = (count + state % 2) // 2
    first_odd = 1 - state % 2
    extra = odd * (count - first_odd) - odd * (odd - 1)
    cumulative = size * count * (count + 1) // 2 + extra
    return end, (count, size * count + odd, cumulative,
                 (index, state, size), (index, last, size))


def typed(answer):
    assert type(answer) is tuple and len(answer) == 2
    state, summary = answer
    assert type(state) is int and type(summary) is Opaque and len(summary) == 5
    assert all(type(n) is int for n in summary[:3])
    for mark in summary[3:]:
        assert mark is None or (type(mark) is tuple and all(type(v) is int for v in mark))
    return state, tuple(summary)


class Session:
    def __init__(self, base, candidate, n, width, color):
        self.color = color
        self.items = [(i % 6, -1 if i % 13 == 0 else i % 5) for i in range(n)]
        args = tuple(map(Opaque, self.items)), scanner(color), join, EMPTY
        opts = dict(width=width, states=23 if color else 1)
        self.engines = (base(*args, **opts), candidate.make(base, *args, **opts))
        self.counts = Counter()
        self.saved = []

    def call(self, op, *args):
        self.counts[op] += 1
        expected = None
        if op == "query":
            lo, hi, s = args
            expected = oracle(self.items, self.color, s, range(lo, hi))
        elif op == "repeat":
            i, n, s = args
            if n > 128:
                assert self.color
                expected = long_run(self.items, i, n, s)
            else:
                expected = oracle(self.items, self.color, s, (i,) * n)
        elif op == "replace":
            for i, value in args[0]:
                self.items[i] = value
            args = (tuple((i, Opaque(v)) for i, v in args[0]),)
        for role, engine in zip(("base", "candidate"), self.engines):
            got = getattr(engine, op)(*args)
            if expected is None:
                assert got is None
            else:
                assert typed(got) == expected, (role, op, args, expected, typed(got))
                self.saved.append((got, expected))


def ordinary(s):
    do = s.call
    do("query", 0, 0, 11)
    do("replace", ())
    for j in range(24):
        pos = (17 * j + 5) % 83
        do("query", 0, 83, j % 23)
        do("query", 7, 77, (5 * j) % 23)
        do("repeat", pos, j % 12, j % 23)
        do("replace", ((pos, (3, 1)), (pos, (j % 8, j % 5))))
        do("repeat", pos, 35, 0)
        do("query", 0, 83, j % 23)
        do("query", 2 + j, 62 + j % 9, 4)
        if j in (9, 21):
            do("clear")


def moving_edits(s):
    do = s.call
    do("query", 0, 73, 0)
    # Move across a retained window, two page boundaries and the clipped leaf.
    positions = (18, 18, 19, 22, 31, 32, 33, 32, 47, 48, 63, 64, 65, 72, 72)
    for j, index in enumerate(positions):
        for lo, hi in ((1, 70), (4, 68), (3, 63), (8, 60), (5, 69)):
            do("query", lo, hi, 0)
        do("repeat", index, 7, 0)
        do("replace", ((index, (0, 0)), (index, (8 + j, 2))))
        if j % 3 == 0:
            do("replace", ((index // 16 * 16, (0, 0)),))
        do("query", 0, 73, 0)
        do("repeat", index, 7, 0)
        do("query", 1, 70, 0)
    do("replace", tuple((i, (0, 0)) for i in range(73)))
    do("query", 0, 73, 0)
    do("replace", ((16, (7, 1)),))
    do("query", 0, 73, 0)
    do("clear")
    do("query", 0, 73, 0)


def rotations(s):
    do = s.call
    for size in (4, 0, 5):
        do("replace", ((3, (2, 0)), (3, (size, 1))))
        do("repeat", 3, 23, 0)
        for start in range(23):
            for n in (0, 1, 2, 19, 20, 21, 2**63 - 1 - start):
                do("repeat", 3, n, start)
        do("query", 0, 9, 2)
    do("clear")
    do("repeat", 3, 2**63 - 1, 0)


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(reference, target):
    base = load("reference", reference).Interval
    candidate = load("candidate", target)
    saved = []
    for scenario, params in ((ordinary, (83, 7, True)), (moving_edits, (73, 16, False)),
                             (rotations, (9, 3, True))):
        session = Session(base, candidate, *params)
        scenario(session)
        print(scenario.__name__, dict(session.counts))
        saved.extend(session.saved)
        del session
    assert all(typed(got) == want for got, want in saved)
    print("PASS", len(saved), "retained replies checked")


if __name__ == "__main__":
    main(*sys.argv[1:])
