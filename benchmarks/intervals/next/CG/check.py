"""Differential checks. Supply the reference interval.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """An immutable unhashable value with no comparison or truth conversion."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, name, value):
        raise TypeError

    def __eq__(self, other):
        raise TypeError

    def __bool__(self):
        raise TypeError


def require(ok):
    if not ok:
        raise AssertionError("interval check failed")


def ordered(base, seed, states, width):
    draw = Random(seed).randrange
    data = [Box(draw(10)) for _ in range(51)]
    zero = Box(())

    def scan(piece, offset, state):
        require(type(piece) is tuple and len(piece) > 0)
        records = []
        for i, obj in enumerate(piece, offset):
            records.append((state, i, obj.value))
            state = (state * 3 + i - obj.value) % states
        return state, Box(tuple(records))

    def join(a, b):
        return Box(a.value + b.value)

    def fresh():
        return make(base, tuple(data), scan, join, zero, width=width, states=states)

    test, other = fresh(), fresh()
    ref = base(tuple(data), scan, join, zero, width=width, states=states)
    original = tuple(data)
    saved = []

    def expect(pair, state, trace):
        require(type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int)
        require(pair[0] == state and type(pair[1]) is Box and pair[1].value == trace)

    def ask(op, a, b, state):
        q = state
        trace = []
        for i in range(a, b) if op == "query" else [a] * b:
            trace.append((q, i, data[i].value))
            q = (3 * q + i - data[i].value) % states
        answer = getattr(test, op)(a, b, state)
        expect(answer, q, tuple(trace))
        expect(getattr(ref, op)(a, b, state), q, tuple(trace))
        if not trace:
            require(answer[1] is zero)
        if len(saved) < 16:
            saved.append((answer, q, tuple(trace)))

    def change(batch):
        require(test.replace(batch) is None and ref.replace(batch) is None)
        for i, value in batch:
            data[i] = value

    n = len(data)
    ask("query", 0, n, 0)
    change(((n - 1, Box(13)),))
    ask("query", 0, n, 0)
    ask("repeat", 4, 0, 0)
    ask("repeat", 4, 79, 0)
    change(((4, data[4]), (4, Box(42)), (4, Box(7))))
    ask("repeat", 4, 79, 0)
    ask("query", 0, n, 0)
    if states == 1 and width == 3:
        for i in range(n + 1):
            for j in range(i, n + 1):
                ask("query", i, j, 0)

    for _ in range(180):
        mode = draw(10)
        if mode <= 3:
            a, b = sorted((draw(n + 1), draw(n + 1)))
            ask("query", a, b, draw(states))
        elif mode == 4:
            ask("query", 0, n, draw(states))
        elif mode <= 6:
            ask("repeat", draw(6), draw(110), draw(states))
        elif mode <= 8:
            change(tuple((draw(n), Box(draw(31))) for _ in range(draw(9))))
        else:
            require(test.clear() is None and ref.clear() is None)
    q, value = scan(original, 0, 0)
    expect(other.query(0, n), q, value.value)
    del test, ref, other
    for pair, state, trace in saved:
        expect(pair, state, trace)


def cycle_tests(base):
    # Compact ordered summaries retain the first and last 4 labels.
    zero = (0, (), ())

    def join(a, b):
        return a[0] + b[0], (a[1] + b[1])[:4], (a[2] + b[2])[-4:]

    def scan(piece, i, q):
        total = zero
        for rule in piece:
            tag = ((q, i),)
            total = join(total, (1, tag, tag))
            q = rule[q]
            i += 1
        return q, total

    draw = Random(2).randrange
    for states in (1, 2, 9, 23, 65):
        chain = tuple(min(i + 1, states - 1) for i in range(states))
        ring = tuple((i + 1) % states for i in range(states))
        random_graph = tuple(draw(states) for _ in range(states))
        items = chain, ring, random_graph
        ref = base(items, scan, join, zero, states=states)
        test = make(base, items, scan, join, zero, states=states)
        for index in range(3):
            for start in reversed(range(states)):
                for count in (1, 9, 2, 11, 65, 139, 10**12, (1 << 63) - 1, 7):
                    actual = test.repeat(index, count, start)
                    require(type(actual) is tuple and type(actual[0]) is int)
                    require(actual == ref.repeat(index, count, start))
        for engine in (test, ref):
            engine.replace(((1, random_graph), (1, chain)))
        require(test.repeat(1, 10**12) == ref.repeat(1, 10**12))


def work(base):
    for factory in (base, lambda *a, **kw: make(base, *a, **kw)):
        calls = [0, 0]

        def scan(piece, start, q):
            calls[0] += len(piece)
            total = 0
            for offset, value in enumerate(piece, start):
                total += q + offset + value
                q = (q + 1) % period
            return q, total

        def join(a, b):
            calls[1] += 1
            return a + b

        for period, n in ((37, (1 << 63) - 1), (9, 9), (257, 514)):
            calls[:] = [0, 0]
            engine = factory((4, -3), scan, join, 0, states=period)
            cycles, end = divmod(n, period)
            expected = cycles * sum(range(period)) + sum(range(end)) - 2 * n
            require(engine.repeat(1, n) == (end, expected))
            print("ring", period, "scanned positions and joins", *calls)
            if period == 9:
                calls[:] = [0, 0]
                require(engine.repeat(1, 9, 1) == (1, 18))
                print("next rotated lap scanned positions and joins", *calls)
            del engine

        def winner(a, b):
            calls[1] += 1
            return a if a.value <= b.value else b

        def minimum(piece, start, q):
            calls[0] += len(piece)
            return q, min(piece, key=lambda item: item.value)

        items = tuple(Box(i) for i in range(512))
        tree = factory(items, minimum, winner, Box(10**6), width=8)
        require(tree.query(0, 512)[1] is items[0])
        tree.replace(((1, Box(900)),))
        require(tree.query(0, 512)[1] is items[0])
        calls[:] = [0, 0]
        tree.replace(((3, Box(990)),))
        require(tree.query(0, 512)[1] is items[0])
        print("unchanged winner scanned positions and joins", *calls)
        for i in (511, 9, 402):
            tree.replace(((i, Box(-i)),))
        require(tree.query(0, 512)[1].value == -511)


def mixed(base):
    def scan(piece, offset, state):
        total = 0
        for i, step in enumerate(piece, offset):
            total += i + state
            state = (state + step) % 301
        return state, total

    data = (1, 2, 3, 4)
    ref = base(data, scan, int.__add__, 0, states=301, width=1)
    test = make(base, data, scan, int.__add__, 0, states=301, width=1)
    for edits in ((), ((0, 2),), ((0, 3), (0, 0)), ((1, -1),)):
        test.replace(edits)
        ref.replace(edits)
        for n in (1, 601, 1 << 17, 3):
            require(test.repeat(0, n, 11) == ref.repeat(0, n, 11))
        require(test.query(0, 4, 2) == ref.query(0, 4, 2))

    def add(piece, offset, state):
        return 0, sum(piece)

    # Exercise eviction, width coarsening and sparse repairs after a full build.
    data = tuple(range(8193))
    test = make(base, data, add, int.__add__, 0, width=1)
    for i in range(300):
        require(test.repeat(i, 1234) == (0, 1234 * i))
    require(test.repeat(1, 1234) == (0, 1234))
    require(test.query(0, len(data)) == (0, sum(data)))
    test.replace(((1, -1),))
    require(test.query(0, len(data)) == (0, sum(data) - 2))
    test.replace(((8192, -9), (30, 5)))
    require(test.query(12, len(data)) == (0, sum(data[12:-1]) - 34))


def adverse(base):
    # Churn every block between whole requests. None can be a real summary.
    items = (None,) * 129

    def empty(piece, offset, state):
        require(type(piece) is tuple and len(piece) > 0)
        return state, None

    e = make(base, items, empty, lambda a, b: None, None, width=4)
    require(e.query(0, 129) == (0, None))
    require(e.query(3, 127) == (0, None))
    require(e.query(0, 128) == (0, None))
    require(e.repeat(1, 10**12) == (0, None))
    for x in range(5):
        e.replace(tuple((i, Box(x)) for i in range(0, 129, 4)))
        require(e.query(0, 129) == (0, None))
    e = make(base, (), empty, lambda a, b: None, None)
    require(e.query(0, 0) == (0, None))
    require(e.clear() is None and e.replace(()) is None)


def main(path):
    spec = spec_from_file_location("trusted_reductions", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states, width in ((1, 1), (1, 3), (1, 8), (1, 80), (7, 4)):
            ordered(base, seed, states, width)
    cycle_tests(base)
    mixed(base)
    adverse(base)
    work(base)
    print("All checks passed. Counts are in reference then candidate order.")


if __name__ == "__main__":
    main(sys.argv[1])
