"""Run with python3 -B check.py path/to/interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

import candidate


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __setattr__ = __eq__ = __lt__ = __iter__ = __bool__ = __repr__ = forbidden


def pair_check(pair, want):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and type(pair[1]) is Opaque
    assert type(pair[1].value) is tuple
    assert (pair[0], pair[1].value) == want


def trace(base, n, width, states, rng):
    identity = Opaque(())

    def visit(q, value, pos):
        return (3 * q + 2 * pos + value + 1) % states

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece and type(offset) is int
        result = []
        for pos, token in enumerate(piece, offset):
            result.append((pos, q, token.value))
            q = visit(q, token.value, pos)
        return q, Opaque(tuple(result))

    def join(a, b):
        return Opaque(a.value + b.value)

    data = [Opaque(1 + 2 * i) for i in range(n)]
    args = (tuple(data), scan, join, identity)
    a = base(*args, width=width, states=states)
    b = candidate.make(base, *args, width=width, states=states)
    saved = []

    def read(lo, hi, state, repeat=False):
        indices = [lo] * hi if repeat else range(lo, hi)
        want = []
        q = state
        for i in indices:
            v = data[i].value
            want.append((i, q, v))
            q = visit(q, v, i)
        expected = (q, tuple(want))
        for obj in (a, b):
            ans = obj.repeat(lo, hi, state) if repeat else obj.query(lo, hi, state)
            pair_check(ans, expected)
            if not want:
                assert ans[1] is identity
            if obj is b:
                saved.append((ans, expected))

    def edit(changes):
        for obj in (a, b):
            assert obj.replace(changes) is None
        for i, item in changes:
            data[i] = item

    if n <= 13:
        for lo in range(n + 1):
            for hi in range(lo, n + 1):
                for q in range(states):
                    read(lo, hi, q)

    edit(())
    if n:
        # Build and reuse two separate windows. Change the entry states of
        # untouched gaps, then touch a gap before the next whole read.
        for step in range(12):
            i = 0 if step < 5 else min(width - 1, n - 1)
            j = n - 1
            edit(((i, Opaque(-1)), (j, Opaque(step + 4)), (i, Opaque(step))))
            read(0, n, step % states)
            read(i, n, (step + 1) % states)
            read(j, 17, step % states, True)
        edit(((0, data[0]), (n // 2, Opaque(11))))
        edit(((n - 1, Opaque(31)),))
        read(0, n, 0)
        edit(tuple((i, Opaque(i)) for i in reversed(range(n))))
        for turn in range(96):
            if turn % 29 == 0:
                assert a.clear() is None and b.clear() is None
            if turn % 4 == 0:
                edit(tuple((rng.randrange(n), Opaque(rng.randrange(100)))
                           for _ in range(rng.randrange(7))))
            state = rng.randrange(states)
            lo = rng.randrange(n + 1)
            read(lo, rng.randrange(lo, n + 1), state)
            read(0, n, state)
            read(rng.randrange(n), rng.randrange(22), state, True)
    del a, b
    for answer, want in saved:
        pair_check(answer, want)


def huge(base):
    # Ordered affine transformations. A transient chain enters a 3-cycle.
    transitions = (1, 2, 3, 4, 2, 6, 3)
    one = Opaque((1, 0))

    def join(a, b):
        x, y = a.value
        u, v = b.value
        return Opaque((x * u % 101, (y * u + v) % 101))

    def scan(piece, offset, state):
        value = one
        for pos, item in enumerate(piece, offset):
            value = join(value, Opaque((state + 2, item.value + pos)))
            state = transitions[state]
        return state, value

    initial = (Opaque(3), Opaque(5))
    args = initial, scan, join, one
    engines = (base(*args, states=7), candidate.make(base, *args, states=7))
    for delta in (5, 8, 2):
        if delta != 5:
            for e in engines:
                e.replace(((1, Opaque(42)), (1, Opaque(delta))))
        for count in (0, 1, 2, 4, 5, 6, 7, 11, 2**49, 2**63 - 1, 13):
            # Independently square the transition of every possible state.
            steps = [(t, q + 2, delta + 1) for q, t in enumerate(transitions)]
            want = [(q, 1, 0) for q in range(7)]

            def compose(left, right):
                return [(right[q][0], a * right[q][1] % 101,
                         (b * right[q][1] + right[q][2]) % 101)
                        for q, a, b in left]

            bits = count
            while bits:
                if bits & 1:
                    want = compose(want, steps)
                steps = compose(steps, steps)
                bits >>= 1
            for q, (s, x, y) in enumerate(want):
                for e in engines:
                    pair_check(e.repeat(1, count, q), (s, (x, y)))
        for e in engines:
            e.clear()


def counts(base, use_candidate, edits):
    work = [0, 0, 0]

    def scan(piece, offset, state):
        work[0] += 1
        work[1] += len(piece)
        return state, sum(piece)

    def join(a, b):
        work[2] += 1
        return a + b

    n = 4099
    rows = list(range(n))
    args = tuple(rows), scan, join, 0
    engine = (candidate.make(base, *args, width=64) if use_candidate
              else base(*args, width=64))
    assert engine.query(0, n) == (0, sum(rows))
    for changes in edits:
        engine.replace(changes)
        for pos, value in changes:
            rows[pos] = value
        assert engine.query(0, n) == (0, sum(rows))
    return tuple(work)


def orbit_counts(base, use_candidate):
    work = [0, 0]

    def scan(piece, offset, state):
        assert piece == (1,) and offset == 0
        work[0] += 1
        return (state + 1) % 31, state

    def join(a, b):
        work[1] += 1
        return a + b

    args = (1,), scan, join, 0
    engine = (candidate.make(base, *args, states=31) if use_candidate
              else base(*args, states=31))
    count = 2**45 + 13
    turns, tail = divmod(count, 31)
    expected = (tail, turns * sum(range(31)) + sum(range(tail)))
    assert engine.repeat(0, count) == expected
    return tuple(work)


def churn(base):
    # Force eviction of indices, per-index paths and answers. None is
    # a legitimate contribution, even though it cannot carry any ordering.
    def scan(piece, offset, state):
        for x in piece:
            state = (state + x) % 9
        return state, None

    engine = candidate.make(base, tuple(range(44)), scan, lambda x, y: None,
                            None, states=9, width=2)
    for i in (*range(44), 0):
        for r in range(35):
            state = r % 9
            count = 50 + r
            assert engine.repeat(i, count, state) == ((state + count * i) % 9, None)
        assert engine.query(0, i) == (sum(range(i)) % 9, None)


def main(path):
    spec = spec_from_file_location("interval", path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = mod.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for n, width in ((0, 1), (1, 3), (8, 1), (13, 3), (33, 4),
                         (64, 4), (65, 8), (87, 7)):
            for states in (1, 5):
                trace(base, n, width, states, rng)
    huge(base)
    churn(base)
    fixed = [((7, -t), (4085, 7000 + t)) for t in range(32)]
    moving = [((t * 107, -1 - t),) for t in range(32)]
    for name, edits in (("cold", []), ("two ends", fixed), ("moving", moving)):
        print(name, "queries", len(edits) + 1, "scans, input positions, joins",
              "base", counts(base, False, edits), "candidate", counts(base, True, edits))
    print("one repeat, scans and joins", "base", orbit_counts(base, False),
          "candidate", orbit_counts(base, True))
    print("All checks passed.")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit(__doc__)
    main(argv[1])
