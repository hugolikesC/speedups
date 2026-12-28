"""Run python3 -B check.py /path/to/interval.py with the reviewed reference."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value operation")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __repr__ = forbidden


def trace(base, seed, n, width, states):
    rng = Random(seed)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        visits = []
        for i, item in enumerate(piece, offset):
            visits.append((state, i, item.value))
            state = (3 * state + i + item.value) % states
        return state, Opaque(tuple(visits))

    def join(a, b):
        return Opaque(a.value + b.value)

    source = tuple(Opaque(i - 5) for i in range(n))
    live = list(source)
    identity = Opaque(())
    args = source, scan, join, identity
    ref = base(*args, width=width, states=states)
    opt = make(base, *args, width=width, states=states)
    mirror = make(base, *args, width=width, states=states)
    saved = []

    def verify(answer, state, expected):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is int and answer[0] == state
        assert type(answer[1]) is Opaque and answer[1].value == expected
        if not expected:
            assert answer[1] is identity

    def compare(op, left, right, state):
        positions = range(left, right) if op == "query" else (left,) * right
        end = state
        sequence = []
        for pos in positions:
            value = live[pos].value
            sequence.append((end, pos, value))
            end = (3 * end + value + pos) % states
        expected = tuple(sequence)
        answer = getattr(opt, op)(left, right, state)
        verify(answer, end, expected)
        verify(getattr(ref, op)(left, right, state), end, expected)
        if len(saved) < 8 or rng.randrange(24) == 0:
            saved.append((answer, end, expected))

    compare("query", 0, n, 0)
    if n:
        for turn in range(420):
            state = rng.randrange(states)
            action = rng.randrange(20)
            if action == 0:
                assert opt.clear() is ref.clear() is None
            elif action <= 4:
                p = rng.randrange(n)
                edits = [(rng.randrange(n), Opaque(rng.randrange(-20, 21)))
                         for _ in range(rng.choice((0, 1, 2, 5, n)))]
                if turn % 3:
                    edits.extend(((p, live[p]), (p, Opaque(turn))))
                edits = tuple(edits)
                assert opt.replace(edits) is ref.replace(edits) is None
                for i, value in edits:
                    live[i] = value
            elif action < 9:
                compare("repeat", rng.randrange(n), rng.randrange(70), state)
            elif action < 13:
                compare("query", 0, n, state)
            else:
                a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                compare("query", a, b, state)
                compare("query", a, b, state)
    assert opt.replace(()) is ref.replace(()) is None
    for left in range(min(12, n + 1)):
        for right in range(left, n + 1):
            compare("query", left, right, (left + right) % states)
    end, output = mirror.query(0, n)
    want, part = scan(source, 0, 0) if n else (0, identity)
    verify((end, output), want, part.value)
    del opt, ref, mirror
    for entry in saved:
        verify(*entry)


def huge(base):
    for states in (1, 17):
        def scan(piece, offset, state):
            total = 0
            for i, item in enumerate(piece, offset):
                total += item * state - i + item
                state = (state + 1) % states
            return state, total

        items = tuple(range(-70, 70))
        engine = make(base, items, scan, int.__add__, 0, states=states)
        for i, value in enumerate(items):
            state = i % states
            for count in (0, 1, 2**62, 2**63 - 1, 2**63 - 1):
                cycles, rem = divmod(count, states)
                total_states = cycles * states * (states - 1) // 2
                total_states += sum((state + j) % states for j in range(rem))
                expected = (state + count) % states, value * (total_states + count) - i * count
                got = engine.repeat(i, count, state)
                assert type(got) is tuple and all(type(x) is int for x in got)
                assert got == expected
        assert engine.replace(((43, 8), (43, -1))) is None
        assert engine.repeat(43, 1) == (1 % states, -44)
        assert engine.clear() is None
        assert engine.repeat(43, 1) == (1 % states, -44)


def movement(base):
    # Test-only counters. Neither calculation depends on the counters.
    def run(factory):
        counters = [0, 0, 0]

        def scan(piece, offset, state):
            counters[0] += 1
            counters[1] += len(piece)
            return state, sum(piece)

        def join(a, b):
            counters[2] += 1
            return a + b

        values = list(range(4096))
        engine = factory(tuple(values), scan, join, 0, width=32)
        work = []
        for edits in ((), ((6, -7),), ((9, -4),), ((4093, -1),), ((4092, -2),),
                      tuple((32 * i, -1) for i in range(64))):
            engine.replace(edits)
            for pos, value in edits:
                values[pos] = value
            counters[:] = [0, 0, 0]
            assert engine.query(0, len(values)) == (0, sum(values))
            work.append(tuple(counters))
        return work

    print("reference scans, positions, joins", run(base))
    print("candidate scans, positions, joins", run(lambda *a, **kw: make(base, *a, **kw)))


def adverse(base):
    # Rotate through three disjoint windows with distinct endpoints.
    total = [0]

    def scan(piece, offset, state):
        total[0] += len(piece)
        return state, sum(piece)

    def run(factory):
        items = tuple(range(1536))
        engine = factory(items, scan, int.__add__, 0, width=16)
        total[0] = 0
        for i in range(48):
            lo = (i % 3) * 512 + i
            hi = lo + 400
            assert engine.query(lo, hi) == (0, sum(items[lo:hi]))
        return total[0]

    print("rotating positions, reference and candidate", run(base),
          run(lambda *a, **kw: make(base, *a, **kw)))


def growing(base):
    def run(factory):
        calls = [0, 0, 0]

        def scan(piece, offset, state):
            calls[0] += 1
            calls[1] += len(piece)
            return state, sum(piece)

        def join(left, right):
            calls[2] += 1
            return left + right

        items = tuple(range(512))
        engine = factory(items, scan, join, 0, width=64)
        for hi in range(1, 257):
            assert engine.query(0, hi) == (0, hi * (hi - 1) // 2)
        prefix = tuple(calls)
        engine.replace(((511, -7),))
        assert engine.query(0, 257) == (0, 256 * 257 // 2)
        engine.clear()
        count = 2**63 - 1
        calls[:] = [0, 0, 0]
        assert engine.repeat(39, count) == (0, 39 * count)
        cold = tuple(calls)
        calls[:] = [0, 0, 0]
        for _ in range(16):
            assert engine.repeat(39, count) == (0, 39 * count)
        return prefix, cold, tuple(calls)

    print("prefix, cold repeat, 16 identical repeats")
    print("reference", run(base))
    print("candidate", run(lambda *a, **kw: make(base, *a, **kw)))


def state_edges(base):
    def scan(piece, offset, state):
        return (state + sum(piece)) % 5, None

    def join(a, b):
        assert a is b is None
        return None

    a = tuple(range(600))
    engine = make(base, a, scan, join, None, width=16, states=5)
    # Equal and unequal splice states, including a one-cell prepend.
    for i in range(150, 0, -1):
        state = i % 3
        got = engine.query(i, 512, state)
        assert got == ((state + sum(a[i:512])) % 5, None)
    # Cache generations roll over repeatedly.
    for i in range(535):
        assert engine.query(i, i + 45) == (sum(a[i:i + 45]) % 5, None)
    engine.replace(((0, 100), (0, 3), (599, 1)))
    assert engine.query(0, 600) == ((sum(a[1:-1]) + 4) % 5, None)


def cycles(base):
    # Count adjacent increases, retaining endpoints. Rotating a cycle can
    # change the answer and reaches the same anchor through a different tail.
    work = [0, 0]

    def join(a, b):
        work[1] += 1
        if a is None or b is None:
            return b if a is None else a
        return a[0], b[1], a[2] + b[2] + (a[1] < b[0])

    def scan(piece, offset, state):
        work[0] += len(piece)
        total = None
        for j, mapping in enumerate(piece, offset):
            symbol = 100 * j + state
            step = (symbol, symbol, 0)
            total = step if total is None else join(total, step)
            state = mapping[state]
        return state, total

    cycle = tuple(range(1, 31)) + (0,)
    branches = (1, 2, 3, 1, 5, 2, 4, 7) + tuple(range(23))
    spec = (cycle, branches)
    a = base(spec, scan, join, None, states=31)
    b = make(base, spec, scan, join, None, states=31)
    for pos in (0, 1):
        for state in (0, 5, 6, 7, 30, 10, 1, 29, 9):
            for count in (2**63 - 1, 247, 248, 249, 10**12 + state, 0):
                work[:] = [0, 0]
                expected = a.repeat(pos, count, state)
                old = tuple(work)
                work[:] = [0, 0]
                assert b.repeat(pos, count, state) == expected
                if (pos, state, count) == (0, 0, 2**63 - 1):
                    print("cold cycle steps and joins, reference and candidate", old, tuple(work))
    for e in (a, b):
        e.replace(((0, branches), (1, cycle)))
    for pos in (0, 1):
        assert b.repeat(pos, 2**61, 17) == a.repeat(pos, 2**61, 17)


def main(base):
    for seed in (1, 2):
        for n, w, s in ((0, 1, 3), (1, 2, 1), (17, 1, 7), (41, 3, 1),
                        (121, 7, 5), (118, 8, 1), (63, 65, 8)):
            trace(base, seed, n, w, s)
    huge(base)
    movement(base)
    adverse(base)
    growing(base)
    state_edges(base)
    cycles(base)
    print("ok")


if __name__ == "__main__":
    spec = spec_from_file_location("trusted_interval", sys.argv[1])
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    main(mod.Interval)
