"""Differential checks and callback counts. The argument is interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

import candidate


class Opaque:
    __slots__ = ("v",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "v", value)

    def _forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = _forbidden


def check_traces(base, seed, n, width, states):
    rng = Random(seed)
    data = [Opaque(i % 11) for i in range(n)]
    unit = Opaque(())

    def walk(pairs, state):
        result = []
        for i, item in pairs:
            result.append((i, item.v, state))
            state = (state * (item.v % 4) + i + item.v) % states
        return state, tuple(result)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        end, trace = walk(enumerate(piece, offset), state)
        return end, Opaque(trace)

    def join(a, b):
        return Opaque(a.v + b.v)

    items = tuple(data)
    first = base(items, scan, join, unit, width=width, states=states)
    second = candidate.make(base, items, scan, join, unit, width=width, states=states)
    engines = first, second
    saved = []

    def result(pair, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is Opaque
        assert (pair[0], pair[1].v) == expected
        if len(saved) < 12:
            saved.append((pair, expected))

    def query(a, b, state):
        expected = walk(((i, data[i]) for i in range(a, b)), state)
        for view in engines:
            result(view.query(a, b, state), expected)

    def repeat(i, count, state):
        expected = walk(((i, data[i]) for _ in range(count)), state)
        for view in engines:
            result(view.repeat(i, count, state), expected)

    def edits(batch):
        for view in engines:
            assert view.replace(batch) is None
        for i, v in batch:
            data[i] = v

    query(0, n, 0)
    edits(())
    if n <= 13:
        for i in range(n + 1):
            for j in range(i, n + 1):
                for state in range(states):
                    query(i, j, state)
    if states == 1 and n >= 28 * width:
        # Force many distinct fragments through one pivot, then trim
        # opposite sides. Inspect every emitted token including offsets.
        for changed in (8, 23, 15):
            for i in range(2, 13):
                for j in range(19, 28):
                    query(i * width - 1, j * width + 1, 0)
            edits(((changed * width, Opaque(changed)),))
            query(0, n, 0)
    if n:
        for step in range(170):
            i = rng.randrange(n)
            state = rng.randrange(states)
            if step % 29 == 0:
                for view in engines:
                    assert view.clear() is None
            elif step % 13 == 0:
                edits(tuple((j, Opaque(rng.randrange(17))) for j in range(n)))
            elif step % 7 == 0:
                edits(((i, data[i]), (i, Opaque(4)), (i, Opaque(9))))
            if step % 3 == 0:
                repeat(i, rng.randrange(81), state)
                repeat(i, 0, state)
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            query(lo, hi, state)
            query(0, n, state)

    for actual, expected in tuple(saved):
        result(actual, expected)


def test_paths(base):
    # Two feeds into the same directed cycle, plus a separate fixed point.
    step = (1, 2, 3, 4, 2, 4, 5, 6, 7, 9)

    def scan(piece, off, state):
        assert len(piece) == 1 and off == 0
        return step[state], bytes((state,))

    engine = candidate.make(base, (Opaque(0),), scan, bytes.__add__, b"", states=10)
    for start in (8, 4, 5, 0, 9, 1, 2, 3, 6, 7, 8):
        state = start
        path = bytearray()
        for _ in range(425):
            path.append(state)
            state = step[state]
        for n in (0, 1, 2, 3, 6, 4, 5, 424, 211, 195, 120, 8, 9, 2):
            result = engine.repeat(0, n, start)
            assert result == (path[n], bytes(path[:n]))
            assert type(result[0]) is int and type(result[1]) is bytes


def phase_counts(base, mode, original):
    # Track logical work outside the answers. The callbacks return the
    # concatenation length, signed sum, and first and last observations.
    counts = [0, 0, 0]
    states = 97 if mode in ("turns", "prefixes") else 1
    values = tuple((i % 5) + 1 for i in range(1024))

    def scan(piece, off, state):
        counts[0] += 1
        counts[1] += len(piece)
        total = 0
        first = off, state
        for i, value in enumerate(piece, off):
            last = i, state
            total += state - value + i
            state = (state + value) % states
        return state, (len(piece), total, first, last)

    def join(a, b):
        counts[2] += 1
        if a is None:
            return b
        if b is None:
            return a
        return a[0] + b[0], a[1] + b[1], a[2], b[3]

    factory = base if original else lambda *a, **k: candidate.make(base, *a, **k)
    engine = factory(values, scan, join, None, width=8, states=states)
    out = []
    if mode == "crossings":
        for center in (32, 96, 32):
            for a in range(16, 32):
                for b in range(16, 32):
                    out.append(engine.query((center - a) * 8, (center + b) * 8))
            engine.replace(((8 * (center - 7), center - 1), (8 * (center + 9), 0)))
    elif mode == "prefixes":
        for start in (2, 51, 19):
            for count in range(1, 96):
                out.append(engine.repeat(0, count, start))
    elif mode == "turns":
        for j in range(96):
            n = (1 << 62) + 3 * j
            end, summary = engine.repeat(0, n, j)
            laps, tail = divmod(n, states)
            total = laps * (sum(range(states)) - states)
            total += sum((j + i) % states - 1 for i in range(tail))
            assert end == (j + n) % states
            assert summary == (n, total, (0, j), (0, (end - 1) % states))
            out.append((end, summary))
        out.append(engine.repeat(1, (1 << 63) - 1, 3))
        engine.replace(((1, 5), (1, 0)))
        out.append(engine.repeat(1, (1 << 63) - 1, 3))
    elif mode == "edits":
        for j in range(48):
            if j:
                engine.replace(((j * 13, j + 30),))
            out.append(engine.query(0, len(values)))
    elif mode == "cold":
        for j in range(8):
            engine.clear()
            out.append(engine.query(0, len(values)))
    return out, tuple(counts)


def test_eviction(base):
    data = tuple(range(400))

    def scan(piece, start, state):
        return state, sum(piece) + start * len(piece) + len(piece) * (len(piece) - 1) // 2

    def join(a, b):
        return a + b

    view = candidate.make(base, data, scan, join, 0, width=1)
    for i in range(129):
        assert view.repeat(i, 6) == (0, 12 * i)
    view.replace(((128, -5), (5, -4)))
    assert view.repeat(5, 6) == (0, 6)
    assert view.repeat(128, 6) == (0, 738)
    assert view.query(1, 4) == (0, 12)
    view.clear()
    assert view.repeat(5, 6) == (0, 6)


def main(path):
    spec = spec_from_file_location("interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, w, s in ((0, 3, 2), (1, 1, 2), (13, 2, 5), (31, 1, 1),
                        (49, 3, 7), (117, 4, 1), (199, 7, 17)):
            check_traces(base, seed, n, w, s)
    test_eviction(base)
    test_paths(base)
    print("mode original / candidate (scan calls, positions, joins)")
    for mode in ("crossings", "prefixes", "turns", "edits", "cold"):
        reference, before = phase_counts(base, mode, True)
        actual, after = phase_counts(base, mode, False)
        assert actual == reference
        print(mode, before, after)
    print("All checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
