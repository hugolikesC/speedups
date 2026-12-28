"""Run with a reviewed reference interval.py path as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

import candidate


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(*args):
        raise AssertionError("unexpected operation on an opaque object")

    __eq__ = __lt__ = __bool__ = __setattr__ = forbidden


def _ordered(base, seed, n, width, states):
    rng = Random(seed)
    def draw(limit):
        return int(rng.random() * limit)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        path = []
        for i, item in enumerate(piece, offset):
            path.append((i, item.value, state))
            state = (state * 2 + i + item.value) % states
        return state, Opaque(tuple(path))

    def join(a, b):
        return Opaque(a.value + b.value)

    values = [Opaque(draw(17)) for _ in range(n)]
    empty = Opaque(())
    spec = tuple(values), scan, join, empty
    ref = base(*spec, width=width, states=states)
    new = candidate.make(base, *spec, width=width, states=states)
    saved = []

    def verify(repeat, a, b, state):
        pairs = [e.repeat(a, b, state) if repeat else e.query(a, b, state)
                 for e in (ref, new)]
        path = []
        for i in ([a] * b if repeat else range(a, b)):
            v = values[i].value
            path.append((i, v, state))
            state = (2 * state + v + i) % states
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
            assert type(pair[1]) is Opaque
            assert pair[0] == state and pair[1].value == tuple(path)
            if not path:
                assert pair[1] is empty
        saved.append((pairs[1], state, tuple(path)))

    def replace(edits):
        for e in (ref, new):
            assert e.replace(edits) is None
        for i, value in edits:
            values[i] = value

    verify(False, 0, n, 0)
    replace(())
    if n:
        for i in range(0, n, width):
            value = Opaque(100 + i)
            replace(((i, Opaque(-5)), (i, value), (i, value)))
            verify(False, 0, n, draw(states))
            if states == 1:
                for change in range(4):
                    replace(((i, Opaque(-10 - change)),))
                    verify(False, 0, n, 0)
        if n > 4 * width:
            replace(((n - 1, Opaque(7)), (width, Opaque(4))))
            verify(False, 0, n, 0)
            for gap in range(1, min(16, n // 2)):
                verify(False, gap, n - gap, 0)
        for i in range(min(n, 9)):
            verify(False, i, n, draw(states))
            verify(False, 0, n - i, draw(states))
        replace(tuple((i, Opaque(i + 1)) for i in range(n)))
        verify(False, 0, n, 0)
    for _ in range(150):
        which = draw(12)
        if which == 0:
            assert ref.clear() is None and new.clear() is None
        elif n and which < 4:
            replace(tuple((draw(n), Opaque(draw(20))) for _ in range(draw(7))))
        elif n and which < 7:
            verify(True, draw(n), draw(65), draw(states))
        else:
            lo = draw(n + 1)
            verify(False, lo, lo + draw(n - lo + 1), draw(states))
    for pair, state, path in saved:
        assert pair[0] == state and pair[1].value == path


def _empty_values(base):
    def scan(piece, offset, state):
        return state, None

    obj = candidate.make(base, tuple(range(17)), scan, lambda a, b: None, None, width=2)
    for index in (0, 16, 10, 12):
        for value in (None, 1, None, 2):
            assert obj.replace(((index, value),)) is None
            assert obj.query(0, 17) == (0, None)
            assert obj.query(1, index + 1) == (0, None)
            assert obj.repeat(index, (1 << 63) - 1) == (0, None)


def _counts(base, factory, pattern):
    counts = [0, 0, 0]

    def scan(piece, offset, state):
        counts[0] += 1
        counts[1] += len(piece)
        return state, sum(piece)

    def join(a, b):
        counts[2] += 1
        return a + b

    items = tuple(range(4096))
    engine = factory(base, items, scan, join, 0, width=16)
    if pattern == "local":
        assert engine.query(0, len(items)) == (0, sum(items))
        total = sum(items) - items[1000]
        for i in range(64):
            assert engine.replace(((1000, -i),)) is None
            assert engine.query(0, len(items)) == (0, total - i)
        return tuple(counts)
    if pattern == "shrinking":
        ranges = [(65 + i * 17, 4031 - i * 19) for i in range(24)]
    else:
        left = [17 + 48 * i for i in range(12)]
        right = [3079 + 48 * i for i in range(12)]
        ranges = list(zip(left, right))
        ranges += [(a, b) for i, a in enumerate(left)
                   for j, b in enumerate(right) if i != j]
    for lo, hi in ranges:
        assert engine.query(lo, hi) == (0, (hi - lo) * (hi + lo - 1) // 2)
    return tuple(counts)


def _runs(base, factory):
    # A four-state tail and a 31-state cycle. The third moment field makes
    # concatenation order observable even for very large repetition counts.
    counts = [0, 0]

    def join(a, b):
        counts[1] += 1
        return a[0] + b[0], a[1] + b[1], a[2] + b[2] + a[0] * b[1]

    def scan(piece, offset, state):
        counts[0] += 1
        total = moment = 0
        for j, value in enumerate(piece):
            x = value + offset + j + 3 * state
            total += x
            moment += j * x
            state = state + 1 if state < 34 else 4
        return state, (len(piece), total, moment)

    obj = factory(base, (5, -7, 200), scan, join, (0, 0, 0), states=35)
    for k in ((1 << 63) - 1, 0, 1, 2, 19, 30, 31, 32, 64, (1 << 45) + 9):
        for start in range(35):
            head = max(0, 4 - start)
            total = moment = 0
            for j in range(min(k, head + 31)):
                state = start + j
                if state >= 35:
                    state -= 31
                copies = 1 if j < head else 1 + (k - 1 - j) // 31
                x = -6 + 3 * state
                total += x * copies
                moment += x * (copies * j + 31 * copies * (copies - 1) // 2)
            end = start + k if start + k < 35 else 4 + (start + k - 4) % 31
            assert obj.repeat(1, k, start) == (end, (k, total, moment))
            if start == 0 and k == (1 << 63) - 1:
                cold = tuple(counts)
    return cold


def _original(base, *args, **kw):
    return base(*args, **kw)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    _empty_values(base)
    for seed in (1, 2):
        for n, width in ((0, 1), (1, 3), (19, 1), (32, 4), (51, 4), (83, 16), (127, 2)):
            for states in (1, 5):
                _ordered(base, seed, n, width, states)
    for name, factory in (("reference", _original), ("candidate", candidate.make)):
        for pattern in ("ranges", "shrinking", "local"):
            print(name, pattern, "(scans, items, joins)", _counts(base, factory, pattern))
        print(name, "first large run (scans, joins)", _runs(base, factory))
    print("ok")


if __name__ == "__main__":
    main(argv[1])
