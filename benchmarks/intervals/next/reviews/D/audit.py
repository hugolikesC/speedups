"""Audit ordered stock profiles against literal balances and a fixed-period oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
import sys


class Opaque:
    """Only callbacks and the verifier read the immutable payload."""

    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unexpected use of an opaque object")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __repr__ = __setattr__ = __delattr__ = forbidden


UNIT = Opaque((0, 0, 0, 0, 0, False))
MAX_COUNT = (1 << 63) - 1


def scan(piece, offset, state):
    """Each station moves a signed number of trays of its local capacity."""
    if type(piece) is not tuple or not piece:
        raise AssertionError("bad scanner input")
    net = low = high = area = 0
    for i, item in enumerate(piece, offset):
        modes, rates = item.value
        net += (1 + i % 4) * rates[state]
        state = modes[state]
        area += net
        low = min(low, net)
        high = max(high, net)
    return state, Opaque((len(piece), net, low, high, area, low < 0))


def join(left, right):
    n, x, a, b, t, _ = left.value
    m, y, c, d, u, _ = right.value
    low = min(a, x + c)
    return Opaque((n + m, x + y, low, max(b, x + d), t + u + m * x, low < 0))


def oracle(data, op, i, stop, state=0):
    """Materialize all balances, or use an exact 8-step lead and 14-step lap."""
    repeat = op == "repeat"
    count = stop if repeat else stop - i
    modes = [state]
    flows = []
    for step in range(min(count, 22) if repeat else count):
        pos = i if repeat else i + step
        transitions, rates = data[pos].value
        flows.append(rates[state] * (pos % 4 + 1))
        state = transitions[state]
        modes.append(state)
    levels = list(accumulate(flows, initial=0))
    if repeat and count > 22:
        # All test controllers reach a cycle by step 8. Periods divide 14.
        if modes[8] != modes[22]:
            raise AssertionError("invalid controller fixture")
        laps, rest = divmod(count - 8, 14)
        drift = levels[22] - levels[8]
        lap = levels[9:23]
        tail = [x + laps * drift for x in lap[:rest]]
        area = (sum(levels[:9]) + laps * sum(lap)
                + 14 * drift * laps * (laps - 1) // 2 + sum(tail))
        # At each phase balances change linearly from the first to last lap.
        levels += [x + (laps - 1) * drift for x in lap] + tail
        net = levels[8 + rest] + laps * drift
        state = modes[8 + rest]
    else:
        area, net = sum(levels), levels[-1]
    low = min(levels)
    return state, (count, net, low, max(levels), area, low < 0)


def fixed(rate):
    return Opaque(((0,), (rate,)))


def ordinary(data, width):
    n = len(data)
    yield "query", 0, n
    yield "query", n, n, 0
    for start in range(25):
        for right in (n, n - start - 1, start + width):
            yield "query", start, right, 0
    yield "replace", ()
    yield "replace", ((0, data[0]), (n - 1, fixed(-8)))
    yield "query", 0, n, 0
    for b in (1, 5, 8, 11, 16, 18):
        pos = b * width
        # Both ranges start one block before the edited position.
        reads = (("query", pos - width + 1, pos + 1, 0),
                 ("query", pos - 1, min(pos + width - 1, n), 0),
                 ("repeat", pos, 10**9 + b, 0), ("query", 0, n, 0))
        yield from reads
        final = fixed(9 - b)
        yield "replace", ((pos, fixed(33)), (n - 1, fixed(b)), (pos, final), (pos, final))
        yield from reads
        yield "query", 1, n, 0
        yield "query", 2, n - 2, 0
    for start in range(0, n, width):
        yield "query", start, min(start + 4, n), 0
    for start in range(4):
        for size in range(1, width + 1):
            yield "query", start, start + size, 0
    yield "clear",
    yield "query", 0, n, 0
    yield "repeat", n - 1, MAX_COUNT


def controller(bias, direction=1):
    # A seven-phase feed, three warmup paths, a two-cycle and a parked mode.
    cycle = tuple((i + direction) % 7 for i in range(7))
    graph = cycle + (8, 9, 10, 11, 3, 13, 14, 15, 16, 6, 18, 19, 20, 21, 9, 23, 22, 24)
    rates = tuple((i * i + 5 * i + bias) % 13 - 6 for i in range(25))
    return Opaque((graph, rates))


def adversarial(data, width):
    index = 23
    crossing = index // width * width - 1
    yield "repeat", index, 5, 7
    yield "repeat", index, MAX_COUNT, 7
    # The next paths join a different phase or an existing transient.
    for mode in (12, 17, 6, 3, 0, 22, 23, 24):
        for count in (5, 0, 1, 4, 7, 8, 9, 10, 14, 22, 23, 2**46 + 3, MAX_COUNT):
            yield "repeat", index, count, mode
        yield "query", index - 1, index + width - 1, mode
    for k in range(1, 141):
        yield "repeat", index, 7 * k + 6, k % 7
    yield "replace", ((1, controller(8)),)
    yield "repeat", index, MAX_COUNT, 7
    yield "query", 0, len(data), 12
    for mode in range(25):
        yield "query", crossing, crossing + width, mode
    yield "replace", ((index, controller(0)), (index, controller(9, -1)))
    for mode in range(25):
        yield "repeat", index, MAX_COUNT, mode
        yield "query", crossing, crossing + width, mode
        yield "query", 0, len(data), mode
    yield "clear",
    yield "repeat", index, MAX_COUNT, 12
    for i in range(len(data)):
        yield "repeat", i, 31, 17
    yield "repeat", index, MAX_COUNT, 12
    yield "replace", ((index, data[index]),)
    yield "repeat", index, MAX_COUNT, 7


def verify(result, expected, where):
    if expected is None:
        if result is not None:
            raise AssertionError(f"{where} mutator returned a value")
        return
    if (type(result) is not tuple or len(result) != 2
            or type(result[0]) is not int or type(result[1]) is not Opaque):
        raise AssertionError(f"{where} wrong reply types")
    facts = result[1].value
    if (type(facts) is not tuple or len(facts) != 6 or type(facts[-1]) is not bool
            or any(type(x) is not int for x in facts[:-1])):
        raise AssertionError(f"{where} wrong profile types")
    got = result[0], facts
    if got != expected:
        raise AssertionError(f"{where} expected {expected}, got {got}")
    if facts[0] == 0 and result[1] is not UNIT:
        raise AssertionError(f"{where} lost supplied identity")


def replay(base, make, script, items, width, states):
    options = dict(width=width, states=states)
    controls = (items, scan, join, UNIT)
    engines = (("reference", base(*controls, **options)),
               ("candidate", make(base, *controls, **options)))
    data = list(items)
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, (op, *args) in enumerate(script(items, width), 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, value in args[0]:
                data[i] = value
        elif op != "clear":
            expected = oracle(data, op, *args)
        for label, engine in engines:
            where = f"{script.__name__} {label} step {step} {op}"
            try:
                actual = getattr(engine, op)(*args)
            except Exception as exc:
                raise AssertionError(f"{where} raised {type(exc).__name__}") from exc
            verify(actual, expected, where)
            if expected is not None:
                saved.append((actual, expected, where))
    for result, expected, where in saved:
        verify(result, expected, where + " on replay")
    print(script.__name__, sum(counts.values()), "calls per engine", counts,
          len(saved) // 2, "retained replies per engine checked")


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    reference_path, candidate_path = sys.argv[1:]
    base = load("interval_reference", reference_path).Interval
    make = load("interval_candidate", candidate_path).make
    # Identical command objects occur at stations with different capacities.
    rates = tuple(fixed(i - 5) for i in range(11))
    modes = tuple(controller(i) for i in range(13))
    replay(base, make, ordinary, tuple(rates[i * 7 % 11] for i in range(238)), 13, 1)
    replay(base, make, adversarial, tuple(modes[i % 13] for i in range(69)), 7, 25)
