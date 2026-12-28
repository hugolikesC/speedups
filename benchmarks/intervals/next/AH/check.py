"""Pass interval.py as the sole argument. No external study modules required."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """Opaque unhashable item or ordered contribution."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def refuse(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = refuse


def unpack(answer):
    assert type(answer) is tuple and len(answer) == 2
    assert type(answer[0]) is int and type(answer[1]) is Box
    return answer[0], answer[1].value


def mixed(base, n, w, states, rng):
    items = [Box(rng.randrange(21)) for _ in range(n)]
    saved = []

    def scan(piece, offset, s):
        assert type(piece) is tuple and piece
        events = []
        for i, x in enumerate(piece, offset):
            events.append((s, i, x.value))
            s = (s * 3 + x.value + i) % states
        return s, Box(tuple(events))

    def join(a, b):
        return Box(a.value + b.value)

    engine = make(base, tuple(items), scan, join, Box(()), width=w, states=states)

    def check(reply, positions, s):
        expected = []
        for i in positions:
            x = items[i].value
            expected.append((s, i, x))
            s = (3 * s + i + x) % states
        result = s, tuple(expected)
        assert unpack(reply) == result
        saved.append((reply, result))

    for lo in range(n + 1):
        for hi in range(lo, n + 1):
            state = (lo + hi) % states
            check(engine.query(lo, hi, state), range(lo, hi), state)
    for turn in range(130):
        state = rng.randrange(states)
        op = rng.randrange(8)
        if not n or op == 0:
            assert engine.clear() is None
        elif op <= 2:
            i = rng.randrange(n)
            edits = ((i, Box(8)), (i, Box(turn)), (i, items[i]) if op == 1
                     else (rng.randrange(n), Box(4)))
            assert engine.replace(edits) is None
            for k, x in edits:
                items[k] = x
        elif op <= 4:
            i, count = rng.randrange(n), rng.randrange(51)
            check(engine.repeat(i, count, state), [i] * count, state)
        else:
            a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            check(engine.query(a, b, state), range(a, b), state)
        check(engine.query(0, n, state), range(n), state)
    assert engine.replace(()) is None
    del engine
    for reply, expected in saved:
        assert unpack(reply) == expected


def last(a, b):
    return a if b is None else b


def nulls(base):
    def scan(piece, offset, state):
        return state, next((v for v in reversed(piece) if v is not None), None)

    items = (None,) * 37
    e = make(base, items, scan, last, None, width=3)
    assert e.repeat(4, (1 << 63) - 1) == (0, None)
    for value in (False, 0, None, 1, True, None):
        assert e.replace(((4, value), (4, value))) is None
        for reply in (e.query(0, 37), e.query(2, 34), e.repeat(4, 31)):
            assert reply[0] == 0 and reply[1] is value
        for i in range(16):
            assert e.query(i, 31 + i % 5)[1] is (value if i <= 4 else None)


def compose(a, b):
    return tuple(b[i] for i in a)


def operator_product(a, b):
    return tuple((b[s][0], compose(v, b[s][1])) for s, v in a)


def orbits(base):
    # Seven transient states enter a cycle at a noncanonical phase.
    size = 37
    edges = tuple(range(1, size)) + (0, 8, 37, 38, 39, 40, 41, 42)
    unit = (0, 1, 2)
    one = tuple((end, (0, 2, 1) if i % 3 else (1, 0, 2))
                for i, end in enumerate(edges))

    def expected(count):
        # Independent binary exponentiation of the entire transition table.
        result = tuple((i, unit) for i in range(len(one)))
        power = one
        while count:
            if count & 1:
                result = operator_product(result, power)
            count //= 2
            power = operator_product(power, power)
        return result

    count = (1 << 63) - 1
    table = expected(count)
    for factory in (base, make):
        calls = [0, 0]

        def scan(piece, offset, state):
            assert offset == 0 and len(piece) == 1
            calls[0] += 1
            return piece[0][state]

        def join(a, b):
            calls[1] += 1
            return compose(a, b)

        args = ((one,), scan, join, unit)
        e = (factory(*args, states=len(one)) if factory is base else
             factory(base, *args, states=len(one)))
        replies = tuple(e.repeat(0, count, i) for i in range(len(one)))
        assert replies == table
        print("orbit", factory.__name__, "scans joins", *calls)
        for length in (0, 1, 3, 8, 9, 17, 36, 37, 40, 61, 1147, 1 << 62):
            assert tuple(e.repeat(0, length, i) for i in range(len(one))) == expected(length)
        assert e.clear() is None
        assert e.repeat(0, count, 43) == table[43]
        assert replies == table


def range_counts(base):
    n, w = 2048, 16
    items = tuple(range(n))
    wide = [(i*w, n - j*w) for i in range(1, 17) for j in range(1, 17)]
    narrow = [(0, 61 + j) for j in range(34)]
    drift = [(i, n - i) for i in range(1, 25)]
    for label, queries, states in (("crossing", wide, 1), ("local", narrow, 1),
                                   ("stateful", wide, 3), ("drift", drift, 3)):
        for factory in (base, make):
            calls = [0, 0, 0]

            def scan(piece, offset, state):
                calls[0] += 1
                calls[2] += len(piece)
                cost = sum(piece)
                return (state + cost) % states, cost

            def join(a, b):
                calls[1] += 1
                return a + b

            args = (items, scan, join, 0)
            e = (factory(*args, width=w, states=states) if factory is base else
                 factory(base, *args, width=w, states=states))
            for i, j in queries:
                s = i % states
                cost = (j - i) * (i + j - 1) // 2
                assert e.query(i, j, s) == ((s + cost) % states, cost)
            print(label, factory.__name__, "scans joins items", *calls)


def edit_counts(base):
    # The first present value on the left absorbs changes on the right.
    items = tuple(Box(i) for i in range(1025))
    for factory in (base, make):
        calls = [0, 0]

        def scan(piece, offset, state):
            calls[0] += 1
            return state, piece[0]

        def join(a, b):
            calls[1] += 1
            return b if a is None else a

        args = (items, scan, join, None)
        e = factory(*args, width=16) if factory is base else factory(base, *args, width=16)
        assert e.query(0, len(items))[1] is items[0]
        for i in range(32):
            pos = (2 * i + 1) * 16
            e.replace(((pos, Box(0)), (pos + 1, Box(i))))
            e.replace(((pos, Box(1)),))
            assert e.query(0, len(items))[1] is items[0]
        print("edits", factory.__name__, "scans joins", *calls)
        old = e.query(0, len(items))
        e.replace(tuple((i, Box(i + 20)) for i in range(len(items))))
        assert e.query(0, len(items))[1].value == 20
        assert old[1] is items[0]


def eviction(base):
    def scaled(factor):
        def scan(piece, offset, state):
            return state, factor * (sum(piece) + len(piece) * offset
                                    + len(piece) * (len(piece) - 1) // 2)
        return make(base, tuple(range(131)), scan, lambda x, y: x + y, 0, width=4)

    left, right = scaled(1), scaled(-1)
    for i in range(131):
        for lo in range(17):
            hi = 131 - i
            if hi >= lo:
                assert left.query(lo, hi) == (0, (hi - lo) * (lo + hi - 1))
        assert right.repeat(i, 73) == (0, -146 * i)
    left.replace(((130, 2), (130, 3)))
    for count in range(130, 267):
        assert left.repeat(130, count) == (0, 133 * count)
        assert right.repeat(130, count) == (0, -260 * count)
    assert right.repeat(5, 73) == (0, -730)


def main(path):
    spec = spec_from_file_location("baseline", path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = mod.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for n, w, states in ((0, 5, 1), (1, 2, 3), (23, 1, 1), (36, 5, 1),
                             (25, 256, 1), (29, 3, 7), (13, 1, 2)):
            mixed(base, n, w, states, rng)
    nulls(base)
    orbits(base)
    range_counts(base)
    edit_counts(base)
    eviction(base)
    print("Checks passed.")


if __name__ == "__main__":
    main(argv[1])
