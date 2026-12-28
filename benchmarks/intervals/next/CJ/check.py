"""Run with python3 -B check.py PATH_TO_INTERVAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, value):
        self.payload = value

    def __eq__(self, other):
        raise AssertionError("opaque equality")

    def __lt__(self, other):
        raise AssertionError("opaque ordering")

    def __bool__(self):
        raise AssertionError("opaque truth test")


def differential(base, rng, n, w, states):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        values = []
        for pos, item in enumerate(piece, offset):
            values.append((pos, state, item.payload))
            state = (3 * state + item.payload + pos) % states
        return state, Opaque(tuple(values))

    def join(a, b):
        return Opaque(a.payload + b.payload)

    raw = [rng.randrange(30) for _ in range(n)]
    items = [Opaque(v) for v in raw]
    engine = make(base, tuple(items), scan, join, Opaque(()), width=w, states=states)
    saved = []

    def verify(result, state, positions):
        expected = []
        for j in positions:
            expected.append((j, state, raw[j]))
            state = (3 * state + raw[j] + j) % states
        assert type(result) is tuple and len(result) == 2
        assert type(result[0]) is int and type(result[1]) is Opaque
        assert result[0] == state and result[1].payload == tuple(expected)
        saved.append((result[1], tuple(expected)))

    def full():
        verify(engine.query(0, n), 0, range(n))

    def change(edits):
        assert engine.replace(edits) is None
        for j, item in edits:
            raw[j], items[j] = item.payload, item

    full()
    assert engine.replace(()) is None
    if n:
        p = n // 2
        for j in (p, p, p, min(p+1, n-1), p, n-1, 0):
            change(((j, items[j]), (j, Opaque(raw[j] + 1))))
            full()
            full()
        change(((p, Opaque(4)), (p, items[p])))
        full()
        for j in range(5):
            verify(engine.query(j % n, n), 0, range(j % n, n))
    for step in range(120):
        s = rng.randrange(states)
        action = rng.randrange(10)
        if step in (38, 99):
            assert engine.clear() is None
        elif not n or action < 5:
            left = rng.randrange(n+1)
            right = rng.randrange(left, n+1)
            verify(engine.query(left, right, s), s, range(left, right))
        elif action < 7:
            j, count = rng.randrange(n), rng.randrange(45)
            verify(engine.repeat(j, count, s), s, (j,) * count)
        elif action < 9:
            change(tuple((rng.randrange(n), Opaque(rng.randrange(30)))
                         for _ in range(rng.randrange(n+1))))
            verify(engine.query(0, n, s), s, range(n))
        else:
            full()
    for left in range(n+1):
        for right in range(left, n+1):
            s = (left + right) % states
            verify(engine.query(left, right, s), s, range(left, right))
    del engine
    assert all(item.payload == previous for item, previous in saved)


def huge(base):
    # The two alternating states contribute different signed weights.
    def scan(piece, start, state):
        total = 0
        for i, v in enumerate(piece, start):
            total += (v + i) * (3 if state else -1)
            state ^= 1
        return state, total

    data = tuple(range(540))
    engine = make(base, data, scan, int.__add__, 0, width=7, states=2)
    other = make(base, data, scan, int.__add__, 0, width=7, states=2)
    for i, v in enumerate(data):
        assert engine.repeat(i, 1) == (1, -2*v)
    for count in (0, 1, 2, 7, 2**52, 2**63 - 1):
        for s in (0, 1):
            factor = 2*(count//2) + (3 if s else -1)*(count % 2)
            assert engine.repeat(9, count, s) == (s ^ (count % 2), 18 * factor)
    assert engine.replace(((9, 5), (9, -17))) is None
    count = 2**63 - 1
    assert engine.repeat(9, count) == (1, -8 * (count - 2))
    assert other.repeat(9, count) == (1, 18 * (count - 2))
    assert engine.clear() is None
    assert engine.repeat(9, count) == (1, -8 * (count - 2))


def gaps(base, seed):
    # None is both a real contribution and the identity for this concatenation.
    def scan(piece, offset, state):
        return state, tuple((j, x) for j, x in enumerate(piece, offset) if x) or None

    def join(a, b):
        if a is None:
            return b
        return a if b is None else a + b

    rng = Random(seed)
    n = 513
    data = [0] * n
    engine = make(base, tuple(data), scan, join, None, width=16)

    def query(lo, hi):
        expected = tuple((i, data[i]) for i in range(lo, hi) if data[i])
        actual = engine.query(lo, hi)
        assert actual == (0, expected or None)

    # Exercise partial-only admission, a clipped final leaf and clear.
    for i in range(90):
        query(i, n-1-i)
    for positions in ((0, 18, 145, 512), (13, 14, 15, 100),
                      (128, 130, 257), tuple(range(160, 192))):
        query(0, n)
        for step in range(8):
            indices = positions if step < 4 else positions[::2]
            edits = tuple((i, rng.randrange(1, 1000)) for i in indices)
            engine.replace(edits)
            for i, value in edits:
                data[i] = value
            query(0, n)
            query(321, 493)
        p = positions[0] + 1
        engine.replace(((p, 508),))
        data[p] = 508
        query(0, n)
        for j in range(4):
            query(j, n-1-j)
        engine.clear()
    # Mix indexed fragments, direct scans and several unobserved writes.
    for step in range(300):
        if step % 47 == 0:
            engine.clear()
        for _ in range(rng.randrange(4)):
            edits = tuple((rng.randrange(n), rng.randrange(11)) for _ in range(rng.randrange(7)))
            engine.replace(edits)
            for i, value in edits:
                data[i] = value
        if step % 3:
            query(0, n)
        else:
            lo = rng.randrange(n+1)
            query(lo, rng.randrange(lo, n+1))


def counts(factory):
    calls = [0, 0]

    def scan(piece, offset, state):
        calls[0] += len(piece)
        return state, sum(piece)

    def join(a, b):
        calls[1] += 1
        return a + b

    n, pos = 4099, 1537
    values = list(range(n))
    engine = factory(tuple(values), scan, join, 0, width=64)
    def full():
        assert engine.query(0, n) == (0, sum(values))

    full()
    cold = tuple(calls)
    for t in range(1, 3):
        values[pos] += 1
        engine.replace(((pos, values[pos]),))
        full()
    setup = tuple(calls)
    for _ in range(32):
        values[pos] += 1
        engine.replace(((pos, values[pos]),))
        full()
    local = tuple(calls)
    # Move each subsequent edit to another leaf, then alternate dense and sparse.
    for i in range(32):
        p = i * 64
        values[p] += 17
        engine.replace(((p, values[p]),))
        full()
    scattered = tuple(calls)
    for t in range(8):
        positions = (37,) if t % 2 else range(0, n, 64)
        edits = tuple((i, values[i] + 1) for i in positions)
        engine.replace(edits)
        for i, v in edits:
            values[i] = v
        full()
    mixed = tuple(calls)
    engine.clear()
    full()
    for t in range(34):
        edits = tuple((i, values[i]+1) for i in (33, 1111, 2222, 3999))
        engine.replace(edits)
        for i, v in edits:
            values[i] = v
        full()
        if t == 1:
            multiple_setup = tuple(calls)
    snapshots = ((0, 0), cold, setup, local, scattered, mixed, multiple_setup, tuple(calls))
    return tuple((c-a, d-b) for (a,b), (c,d) in zip(snapshots, snapshots[1:]))


def main(path):
    spec = spec_from_file_location("reviewed_interval", path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = mod.Interval
    for seed in (1, 2):
        rng = Random(seed)
        gaps(base, seed)
        for n, width in ((0, 7), (1, 1), (5, 1), (17, 3), (27, 4), (32, 5), (19, 64)):
            for states in (1, 5):
                differential(base, rng, n, width, states)
    print("Scanned items and joins for cold, setup, local, scattered, mixed, four-site setup, four-site use")
    print("original ", counts(base))
    print("candidate", counts(lambda *a, **kw: make(base, *a, **kw)))
    huge(base)
    print("All checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
