"""Differential checks for a machine sensor log with optional phase correction."""

import importlib.util
import sys


START, PERIOD = 13, 17
STATES = START + PERIOD
KEEP = 96
MAX = (1 << 63) - 1


class Opaque:
    __slots__ = ("value",)

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unsupported operation on an opaque value")

    __setattr__ = __delattr__ = __hash__ = __bool__ = __len__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __iter__ = __getitem__ = __reduce_ex__ = forbidden


ZERO = Opaque((0, 0, (), ()))


def scanner(states):
    def scan(piece, offset, state):
        if (type(piece) is not tuple or not piece or type(offset) is not int
                or type(state) is not int or not 0 <= state < states):
            raise AssertionError("invalid scan arguments")
        records = []
        rise = 0
        for i, sample in enumerate(piece, offset):
            raw, reset = sample.value
            reading = raw - i % 7 - state
            if records and reading > records[-1][1]:
                rise += reading - records[-1][1]
            records.append((i, reading, reset))
            if reset or states == 1:
                state = 0
            elif state == states - 1:
                state = START
            else:
                state += 1
        return state, Opaque((len(piece), rise, tuple(records[:KEEP]), tuple(records[-KEEP:])))
    return scan


def join(left, right):
    n, a, head, tail = left.value
    m, b, front, back = right.value
    if not n:
        return right
    if not m:
        return left
    change = max(0, front[0][1] - tail[-1][1])
    return Opaque((n + m, a + b + change, (head + front)[:KEEP], (tail + back)[-KEEP:]))


def reference(data, states, method, args):
    """Compute from raw pairs without the callbacks, cached segments or powers."""
    if method == "clear":
        return None
    if method == "replace":
        for pos, item in args[0]:
            data[pos] = item.value
        return None
    lo, end, *entry = args
    s = entry[0] if entry else 0
    if method == "query":
        log = []
        for i in range(lo, end):
            raw, reset = data[i]
            log.append((i, raw - (s + i % 7), reset))
            s = 0 if reset else (s + 1) % states
            if states > 1 and not reset and s == 0:
                s = START
        rise = sum(max(y[1] - x[1], 0) for x, y in zip(log, log[1:]))
        return s, (end - lo, rise, tuple(log[:KEEP]), tuple(log[-KEEP:]))

    raw, reset = data[lo]
    n = end

    def phase(t):
        if not t:
            return s
        if states == 1 or reset:
            return 0
        return s + t if s + t < START else START + (s + t - START) % PERIOD

    def record(t):
        return lo, raw - (phase(t) + lo % 7), reset

    # Each upward change equals a decrease in phase. Count wrap positions
    # directly. A reset affects just the first pair of consecutive readings.
    if n < 2 or states == 1:
        rise = 0
    elif reset:
        rise = s
    else:
        wraps = max(0, 1 + (s + n - 1 - STATES) // PERIOD)
        rise = (PERIOD - 1) * wraps
    head = tuple(record(t) for t in range(min(n, KEEP)))
    tail = tuple(record(t) for t in range(max(n - KEEP, 0), n))
    return phase(n), (n, rise, head, tail)


def ordinary(items):
    n = len(items)
    yield "query", (0, n)
    yield "query", (n, n)
    for lo in range(141):
        if lo % 35 == 0:
            yield "repeat", (lo, 4)
            yield "query", (lo, n)
        yield "query", (lo, lo + (31, 32, 33, 40)[lo % 4])
    yield "replace", ((),)
    yield "replace", (((16, items[16]),),)
    for batch in (((16, Opaque((71, False))), (16, Opaque((83, True))),
                   (n - 1, Opaque((64, False)))), ((0, items[16]),)):
        yield "replace", (batch,)
        for lo, hi in ((0, n), (1, n), (2, n - 1), (7, n), (1, 33),
                       (0, 128), (16, 176), (127, n), (1, n)):
            yield "query", (lo, hi)
        yield "repeat", (16, 5)
        yield "clear", ()
        yield "query", (0, n)


def adversarial(items):
    n, pos = len(items), 19
    for s in (0, 27, 0):
        for lo, hi in ((0, n), (7, n), (0, 56), (13, 52), (56, n), (n, n)):
            yield "query", (lo, hi, s)

    # First enter the cycle at phase 20. Join it from another phase, then
    # from a startup path which meets that known route before its anchor.
    for s, counts in ((20, (0, 1, 8, 9, 16, 12, 17, 18, 34, 35, MAX)),
                      (22, (9, 14, 11, 15, 16, MAX)),
                      (8, (9, 11, 12, 13, MAX)), (0, (9, 19, 20, 21, MAX))):
        for count in counts:
            yield "repeat", (pos, count, s)
    for s in range(STATES):
        distance = 20 - s if s <= 20 else 20 + PERIOD - s
        for count in (max(0, distance - 1), distance, distance + 1,
                      distance + PERIOD, distance + PERIOD + 1, MAX - s):
            yield "repeat", (pos, count, s)
    for k in range(19, 40):
        yield "repeat", (pos, k * PERIOD + 3, 20)

    # Two identical samples at distinct offsets. Leave a path unfinished,
    # replace its sample twice, then change the other sample and rebuild.
    yield "repeat", (pos + 1, 10, 0)
    yield "replace", (((pos + 1, items[pos + 1]), (pos + 1, Opaque((84, False))),
                       (pos + 1, Opaque((41, True)))),)
    for batch in (None, ((pos, Opaque((15, True))), (n - 1, Opaque((73, True)))),
                  tuple((i, items[pos]) for i in (*range(0, n, 7), pos, pos + 1))):
        if batch:
            yield "replace", (batch,)
        for i in (pos, pos + 1):
            for count, state in ((10, 0), (11, 0), (MAX, 20), (MAX - 1, 29)):
                yield "repeat", (i, count, state)
        for s in (0, 27, 0):
            yield "query", (0, n, s)
            yield "query", (13, 52, s)

    # More than 4,096 distinct (position, phase) edges. Old answers may
    # outlive their graphs. Edit one such position and retain its neighbour.
    for i in range(n):
        yield "repeat", (i, STATES + 1, 0)
    yield "repeat", (pos, MAX, 20)
    yield "replace", (((pos, Opaque((22, True))),),)
    for i in (pos, pos + 1, n - 1):
        yield "repeat", (i, STATES + 1, 0)
        yield "repeat", (i, MAX, 20)
    yield "clear", ()
    yield "query", (0, n, 27)
    yield "repeat", (pos, MAX, 20)


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(same(a, b) for a, b in zip(actual, expected))
    return actual == expected


def verify(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError(f"{where} expected None")
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError(f"{where} invalid reply type")
    if expected[1][0] == 0 and reply[1] is not ZERO:
        raise AssertionError(f"{where} lost supplied identity")
    if not same((reply[0], reply[1].value), expected):
        raise AssertionError(f"{where} state, contribution or type mismatch")


def run(base, make, scenario, n, width, states):
    samples = [Opaque(((i * 37 + 11) % 101, i % 43 == 35)) for i in range(n)]
    samples[20] = samples[19]
    items = tuple(samples)
    data = [x.value for x in items]
    inputs = items, scanner(states), join, ZERO
    opts = dict(width=width, states=states)
    engines = (("base", base(*inputs, **opts)), ("candidate", make(base, *inputs, **opts)))
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for number, (method, args) in enumerate(scenario(items), 1):
        expected = reference(data, states, method, args)
        counts[method] += 1
        for name, engine in engines:
            where = f"{scenario.__name__} step {number} {name} {method}"
            try:
                reply = getattr(engine, method)(*args)
            except Exception as error:
                raise AssertionError(f"{where} raised {type(error).__name__}") from error
            verify(reply, expected, where)
            if expected is not None:
                saved.append((reply, expected, where))
    for reply, expected, where in saved:
        verify(reply, expected, "saved " + where)
    print(scenario.__name__, sum(counts.values()), "calls per engine", counts,
          len(saved), "saved replies rechecked")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    _, original, candidate = sys.argv
    interval = load("original", original)
    target = load("candidate", candidate)
    run(interval.Interval, target.make, ordinary, 181, 9, 1)
    run(interval.Interval, target.make, adversarial, 149, 7, STATES)
    print("PASS for two deterministic streams only. The 2,048-reply reset is untested.")
