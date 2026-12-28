"""Pass the reference interval.py path as the only command line argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from candidate import make

MAX = (1 << 63) - 1


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected or mutated")

    __setattr__ = __eq__ = __ne__ = __lt__ = __bool__ = __repr__ = forbidden


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and type(pair[1]) is Opaque
    return pair[0], pair[1].value


def mixed(base, seed, states, width):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        log = []
        for i, obj in enumerate(piece, offset):
            log.append((i, state, obj.value))
            state = (obj.value * state + i + 1) % states
        return state, Opaque(tuple(log))

    def join(a, b):
        return Opaque(a.value + b.value)

    identity = Opaque(())
    data = [Opaque(pick(9)) for _ in range(27)]
    args = tuple(data), scan, join, identity
    engine = make(base, *args, states=states, width=width)
    original = base(*args, states=states, width=width)
    saved = []
    for turn in range(105):
        if turn % 29 == 0:
            assert engine.clear() is original.clear() is None
        if turn % 8 == 3:
            pos = pick(len(data))
            edit = ((pos, Opaque(pick(9))), (pick(len(data)), data[0]),
                    (pos, Opaque(pick(9))), (pos, Opaque(pick(9))))
            if turn == 3:
                edit = ()
            assert engine.replace(edit) is original.replace(edit) is None
            for i, item in edit:
                data[i] = item
        state = pick(states)
        if turn % 3 == 0:
            i, count = pick(5), pick(45)
            s = state
            trace = []
            for _ in range(count):
                s, part = scan((data[i],), i, s)
                trace.extend(part.value)
            expected = s, tuple(trace)
            got = engine.repeat(i, count, state)
            ref = original.repeat(i, count, state)
        else:
            x, y = sorted((pick(28), pick(28))) if turn % 4 else (0, 27)
            expected = (state, ()) if x == y else unpack(scan(tuple(data[x:y]), x, state))
            got = engine.query(x, y, state)
            ref = original.query(x, y, state)
        assert unpack(got) == expected == unpack(ref)
        saved.append((got, expected))
    del engine, original
    for pair, expected in saved:
        assert unpack(pair) == expected


def history_checks(base):
    # Noncommuting finite maps. Each contribution maps five labels to five
    # labels. The oracle steps through the combined state and label until
    # that pair recurs, independently for each of the five input labels.
    unit = tuple(range(5))

    def test(edges, starts):
        n = len(edges)
        maps = tuple(tuple((x * (1 + s % 3) + s + 1) % 5 for x in unit)
                     for s in range(n))

        def combine(a, b):
            return tuple(b[v] for v in a)

        def scan(piece, offset, s):
            out = unit
            for i in range(offset, offset + len(piece)):
                if i == 1:
                    out = combine(out, maps[s])
                    s = edges[s]
            return s, out

        def expected(s, length):
            out = []
            for label in unit:
                pair = s, label
                visited = {}
                steps = []
                while len(steps) < length and pair not in visited:
                    visited[pair] = len(steps)
                    steps.append(pair)
                    v, x = pair
                    pair = edges[v], maps[v][x]
                if len(steps) < length:
                    start = visited[pair]
                    pair = steps[start + (length - start) % (len(steps) - start)]
                out.append(pair[1])
            return pair[0], tuple(out)

        engine = make(base, (None, None), scan, combine, unit, states=n)
        for s in starts:
            for count in (2, MAX, 0, 1, n - 1, n, n + 1, 5, 13, MAX - 7, 1 << 62):
                result = engine.repeat(1, count, s)
                assert type(result) is tuple and type(result[0]) is int
                assert type(result[1]) is tuple and all(type(x) is int for x in result[1])
                assert result == expected(s, count), (edges, s, count)

    for edges in product(range(3), repeat=3):
        test(edges, range(3))
    # Enter an already known cycle in different phases, then join a known tail.
    test((1, 2, 3, 4, 1, 2, 5, 3, 6, 7), (0, 5, 6, 9, 8, 1, 2, 3, 4))
    test(tuple(range(1, 71)) + (12,), (0, 63, 70, 36, 1))
    test((0,), (0,))


def boundaries(base):
    blank = make(base, (), lambda p, i, s: (s, None), lambda x, y: None, None)
    assert blank.query(0, 0) == (0, None)
    assert blank.clear() is None and blank.replace(()) is None

    # The contribution itself may be None, even in a populated cache.
    def none_scan(piece, offset, s):
        return (s + len(piece)) % 4, None

    def no_value(a, b):
        assert a is b is None
        return None

    engine = make(base, (None,) * 134, none_scan, no_value, None, width=1, states=4)
    for i in range(134):
        assert engine.repeat(i, MAX, i % 4) == ((i + MAX) % 4, None)
    for length in range(1, 145):
        assert engine.repeat(0, length) == (length % 4, None)
    assert engine.query(0, 134, 1) == (3, None)

    # Interleaved instances, sparse states, clipped blocks and invalidation.
    def single(piece, offset, state):
        return state, sum((i + 1) * item for i, item in enumerate(piece, offset))

    def plus(a, b):
        return a + b

    nums = tuple(range(14))
    left = make(base, nums, single, plus, 0, width=3, states=100)
    right = make(base, nums, single, plus, 0, width=3, states=100)
    old = left.repeat(3, MAX, 92)
    for state in range(100):
        assert left.query(0, 14, state) == single(nums, 0, state)
    left.replace(((3, -4), (3, 17), (13, -8)))
    assert left.repeat(3, MAX, 92) == (92, 68 * MAX)
    assert right.repeat(3, MAX, 92) == old == (92, 12 * MAX)
    changed = nums[:3] + (17,) + nums[4:13] + (-8,)
    for lo in range(15):
        for hi in range(lo, 15):
            assert left.query(lo, hi, 2) == single(changed[lo:hi], lo, 2)
    left.clear()
    assert left.query(0, 14) == single(changed, 0, 0)

    # A large declared state space need not be allocated.
    wide = make(base, (2,), single, plus, 0, states=10**30)
    assert wide.repeat(0, MAX, 10**25) == (10**25, 2 * MAX)

    def cycle(piece, offset, state):
        return (state + len(piece)) % 2050, sum(piece)

    # Two distinct orbits exceed the shared edge budget.
    quota = make(base, (-3, 4), cycle, plus, 0, states=2050)
    for i in (0, 1, 0):
        assert quota.repeat(i, MAX, 19) == ((19 + MAX) % 2050, (-3, 4)[i] * MAX)


def measure(base, states, count, starts):
    def run(factory):
        calls = [0, 0]

        def scan(piece, offset, state):
            calls[0] += 1
            return (state + 1) % states, state - 5

        def join(a, b):
            calls[1] += 1
            return a + b

        obj = factory((0,), scan, join, 0, states=states)
        return [obj.repeat(0, count, s) for s in starts], calls

    a, ca = run(base)
    b, cb = run(lambda *args, **kw: make(base, *args, **kw))
    assert a == b
    print(states, "states,", len(starts), "requests of length", count,
          "reference scans/joins", ca, "candidate scans/joins", cb)


def main():
    spec = spec_from_file_location("reference_interval", sys.argv[1])
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states, width in ((1, 1), (2, 3), (7, 5), (65, 2), (85, 100)):
            mixed(base, seed, states, width)
    history_checks(base)
    boundaries(base)
    measure(base, 31, MAX, range(31))
    measure(base, 32, 32, (0, 16))
    print("All checks passed.")


if __name__ == "__main__":
    main()
