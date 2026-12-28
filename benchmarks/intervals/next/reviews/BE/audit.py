"""Ordered interval audit for an editable rotary marking program."""

import importlib.util
from random import Random
import sys


class Box:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, *fields):
        object.__setattr__(self, "data", fields)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside its contract")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = forbidden


EMPTY = Box(0, 0, (), ())
EDGE = 4
LIMIT = (1 << 63) - 1


def scan(piece, offset, state):
    if (type(piece) is not tuple or not piece or type(offset) is not int
            or type(state) is not int or not 0 <= state < 17):
        raise AssertionError("invalid scanner arguments")
    marks = []
    total = 0
    for pos, command in enumerate(piece, offset):
        ticks, code = command.data
        if code is not None:
            marks.append((pos, state, code))
            total += state
        state = 0 if ticks == -1 else state + ticks
        if state >= 17:
            state = 10 + (state - 17) % 7
    if not marks:
        return state, EMPTY
    return state, Box(len(marks), total, tuple(marks[:EDGE]), tuple(marks[-EDGE:]))


def join(left, right):
    n, a, head, tail = left.data
    m, b, first, last = right.data
    if not n:
        return right
    if not m:
        return left
    return Box(n + m, a + b, (head + first)[:EDGE], (tail + last)[-EDGE:])


def long_expected(index, count, state, code):
    # Only a unit advance with a mark is used at huge counts.
    def phase(t):
        return t if t < 10 else 10 + (t - 10) % 7

    def prefix(t):
        rounds, spare = divmod(max(0, t - 10), 7)
        return (sum(range(min(t, 10))) + rounds * sum(range(10, 17))
                + sum(range(10, 10 + spare)))

    def edge(t):
        return tuple((index, phase(j), code) for j in range(t, t + EDGE))

    end = state + count
    return phase(end), (count, prefix(end) - prefix(state), edge(state), edge(end - EDGE))


def expected(data, op, args):
    if op == "clear":
        return None
    if op == "replace":
        for pos, command in args[0]:
            data[pos] = command.data
        return None

    start, end = args[:2]
    state = args[2] if len(args) > 2 else 0
    if op == "query":
        positions = range(start, end)
    else:
        if end > 256:
            ticks, code = data[start]
            if ticks != 1 or code is None:
                raise ValueError("unsupported large test case")
            return long_expected(start, end, state, code)
        positions = [start] * end

    # Interpret each motor tick separately, retaining the complete print log.
    log = []
    for pos in positions:
        ticks, code = data[pos]
        if code is not None:
            log.append((pos, state, code))
        if ticks < 0:
            state = 0
        for _ in range(ticks):
            state = state + 1 if state != 16 else 10
    return state, (len(log), sum(row[1] for row in log),
                   tuple(log[:EDGE]), tuple(log[-EDGE:]))


def ordinary(items, rng):
    n = len(items)
    yield "query", 0, n
    yield "replace", ()
    for turn in range(24):
        i = rng.randrange(n)
        state = rng.randrange(17)
        lo, hi = max(0, i - 13), min(n, i + 40)
        yield "query", lo, hi, state
        yield "repeat", i, turn, state
        yield "replace", ((i, Box(0, None)), (rng.randrange(n), Box(-1, None)),
                          (i, Box(turn % 5, turn - 12)))
        yield "repeat", i, turn, state
        yield "query", lo, hi, state
        if turn % 6 == 5:
            yield "clear",
        yield "query", 0, n
    yield "query", n, n


def adversarial(items):
    n = len(items)
    last = n - 1

    def probes():
        for s in (0, 8, 16, 0):
            yield "query", 0, n, s
        for a, b in ((0, 80), (80, n), (1, n), (79, 81), (80, last), (240, n)):
            yield "query", a, b, 8
        yield "repeat", last, LIMIT, 0

    yield from probes()
    for batch in (
        ((79, Box(1, None)),),
        ((79, Box(1, None)),),  # new object, identical silent transition
        ((79, Box(2, None)), (78, Box(3, None))),
        ((80, Box(1, 1)),),    # True and 1 must remain distinguishable
        ((last, Box(1, 0)), (79, items[79]), (last, Box(1, False))),
        ((last, Box(1, 0)),),
        ((80, Box(2, None)), (80, items[80]), (last, items[last])),
    ):
        yield "replace", batch
        yield from probes()

    # Rebuild one side while the root is dirty. Edit both sides before
    # reading the root again, including both grains in the clipped page.
    yield "replace", ((79, Box(6, None)), (246, Box(1, True)))
    yield "query", 0, 80, 8
    yield "replace", ((74, Box(4, None)), (241, Box(1, None)))
    yield "query", 220, n, 16
    yield "replace", ((246, Box(1, -1)), (79, Box(1, None)))
    yield from probes()

    # Force exact interval eviction and then cross the dense edit threshold.
    for i in range(131):
        yield "query", i, n - i % 11, i % 17
    for blocks in (24, 25, 26):
        yield "replace", tuple((5 * i, Box(i % 3, blocks)) for i in range(blocks))
        yield "query", n, n, 16
        yield "repeat", 80, 3, 8
        yield "query", 0, last, 8
        yield "query", 0, last, 8
        if blocks == 26:
            yield "replace", ((last, Box(1, -7)),)
        yield from probes()

    yield "clear",
    for count in (*range(70), 17, 11, 5, 2**62, LIMIT):
        yield "repeat", last, count
    for s in range(17):
        yield "repeat", last, LIMIT - s, s
    yield "repeat", last, LIMIT - 17, 0
    for pos in range(n):
        yield "repeat", pos, 3, pos % 17
    yield from probes()
    yield "replace", ((last, Box(1, 2**81)),)
    yield "repeat", last, LIMIT
    yield "clear",
    yield from probes()


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def verify(reply, want):
    if want is None:
        if reply is not None:
            raise AssertionError("mutator must return None")
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Box:
        raise AssertionError("wrong reply shape or contribution type")
    got = reply[0], reply[1].data
    if not same(got, want):
        raise AssertionError(f"expected {want!r}, received {got!r}")


def check_formula():
    data = [(1, True)]
    for state in range(17):
        for count in (4, 7, 10, 16, 17, 18, 39, 70):
            direct = expected(data, "repeat", (0, count, state))
            if not same(direct, long_expected(0, count, state, True)):
                raise AssertionError("unit tick formula disagrees with direct replay")


def exercise(base, make, name, items, width, script):
    data = [x.data for x in items]
    initial = tuple(data)
    args = items, scan, join, EMPTY
    engines = (("original", base(*args, width=width, states=17)),
               ("candidate", make(base, *args, width=width, states=17)))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, (op, *params) in enumerate(script, 1):
        counts[op] += 1
        want = expected(data, op, params)
        for label, engine in engines:
            where = f"{name} {label} operation {number} {op}"
            try:
                reply = getattr(engine, op)(*params)
                verify(reply, want)
                if want is not None:
                    if ((op == "query" and params[0] == params[1])
                            or (op == "repeat" and params[1] == 0)):
                        if reply[1] is not EMPTY:
                            raise AssertionError("lost supplied identity")
                    saved.append((where, reply, want))
            except Exception as error:
                raise AssertionError(f"{where} failed at counts {counts}") from error
    for where, reply, want in saved:
        try:
            verify(reply, want)
        except Exception as error:
            raise AssertionError(f"saved reply changed for {where}") from error
    if not same(tuple(x.data for x in items), initial):
        raise AssertionError("changed original program")
    print(name, sum(counts.values()), "calls per engine", counts, len(saved), "saved replies checked")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    _, original, candidate = sys.argv
    check_formula()
    base = load("original", original).Interval
    make = load("candidate", candidate).make
    rng = Random(1)
    program = tuple(Box(rng.randrange(-1, 10), rng.choice((None, False, 0, True, 1, -2)))
                    for _ in range(97))
    exercise(base, make, "ordinary", program, 13, ordinary(program, rng))

    silent, stamp = Box(0, None), Box(1, True)
    program = tuple(stamp if i in (80, 240, 246) else silent for i in range(247))
    exercise(base, make, "adversarial", program, 17, adversarial(program))
    print("PASS. Two bounded traces with 17 states. Huge counts cover unit ticks only.")
