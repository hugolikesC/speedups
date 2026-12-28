"""Check two editable production schedules against direct inventory accounting."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def forbidden(self, *args):
        raise AssertionError("comparison, truth test or mutation of opaque data")

    __setattr__ = __delattr__ = __bool__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


class Slot(Opaque):
    __slots__ = ()


class Summary(Opaque):
    __slots__ = ()


EMPTY = (0, 0, 0, 0, 0, None)


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
        raise AssertionError("invalid scanner arguments")
    net = area = low = high = 0
    for i, slot in enumerate(piece, offset):
        if type(slot) is not Slot or not 0 <= state < len(slot.data):
            raise AssertionError("invalid slot or phase")
        dispatch = i % 4 == 3
        last = (i, state, dispatch)
        state, units = slot.data[state]
        net += units - 3 * dispatch
        area += net
        low, high = min(low, net), max(high, net)
    return state, Summary((len(piece), net, area, low, high, last))


def join(left, right):
    n, x, a, low, high, last = left.data
    m, y, b, lower, higher, final = right.data
    return Summary((n + m, x + y, a + b + x * m, min(low, x + lower),
                    max(high, x + higher), final if m else last))


# Both programs reach a five-phase cycle after at most three visits.
STATION = 43
BEFORE = tuple(zip((7, 2, 3, 4, 5, 1, 7, 8, 4, 10, 3, 12, 8),
                   (2, 0, 7, 1, 4, 2, 7, 0, 9, 3, 1, 4, 7)))
AFTER = tuple(zip((9, 5, 1, 2, 3, 4, 7, 8, 2, 10, 5, 12, 8),
                  (6, 5, 1, 9, 0, 6, 2, 3, 1, 7, 4, 2, 7)))


def long_run(table, count, state):
    """Sum the five progressions of balances in this specific test fixture."""
    if table not in (BEFORE, AFTER):
        raise AssertionError("unexpected long repetition")
    net = area = low = high = 0
    for _ in range(3):
        state, units = table[state]
        net += units - 3
        area += net
        low, high = min(low, net), max(high, net)
    if state not in range(1, 6):
        raise AssertionError("incorrect fixture tail")
    slope = sum(table[q][1] for q in range(1, 6)) - 15
    remaining = count - 3
    start = state
    for j in range(5):
        incoming = state
        state, units = table[state]
        net += units - 3
        visits = (remaining + 4 - j) // 5
        final = net + (visits - 1) * slope
        area += visits * (net + final) // 2
        low, high = min(low, net, final), max(high, net, final)
        if j == (remaining - 1) % 5:
            end, total, last = state, final, (STATION, incoming, True)
    if state != start:
        raise AssertionError("incorrect fixture period")
    return end, (count, total, area, low, high, last)


def oracle(data, op, *args):
    if op == "replace":
        for i, table in args[0]:
            data[i] = table
        return None
    if op == "clear":
        return None
    first, limit = args[:2]
    state = args[2] if len(args) == 3 else 0
    if op == "repeat" and first == STATION and limit > 32:
        return long_run(data[first], limit, state)
    indices = range(first, limit) if op == "query" else (first,) * limit
    history = [0]
    last = None
    for index in indices:
        pickup = (index + 1) % 4 == 0
        last = (index, state, pickup)
        state, units = data[index][state]
        history.append(history[-1] + units - (3 if pickup else 0))
    return state, (len(indices), history[-1], sum(history), min(history), max(history), last)


def ordinary():
    rng = Random(1)
    plan = tuple(((0, rng.randrange(4)),) for _ in range(139))
    yield plan, 11, 1
    for day in range(6):
        for start in range(9):
            yield "query", start, 139 - start % 3
        lo, hi = 3, 138
        yield "query", lo, hi
        for positions in ((60,), (59, 63), (3, 137), (137,), (15, 15, 111), (0, 138)):
            edits = tuple((p, ((0, rng.randrange(5)),)) for p in positions)
            yield "replace", edits
            yield "repeat", positions[0], day + 1
            yield "query", lo, hi
        start = rng.randrange(120)
        yield "query", start, start + 17
        yield "query", start, start
        yield "replace", ()
        if day % 2:
            yield "clear",
    yield "query", 0, 139
    yield "clear",


def rotation(shift, extra=0):
    return tuple(((q + shift) % 13, (3 * q + extra) % 7) for q in range(13))


def adversarial():
    plan = tuple(BEFORE if i == STATION else rotation(1 + i % 12) for i in range(263))
    yield plan, 13, 13
    full = ("query", 5, 259, 0)
    yield full
    for i in range(1, 14):
        yield "query", i, 263 - i % 4, i % 13
    yield full
    # Grow a window to the left, then right. Change the entry phase to
    # its suffix, then change the yield without changing that phase.
    for edits in (
        ((137, rotation(1)),),
        ((137, rotation(1, 4)),),
        ((132, rotation(8)),),
        ((142, rotation(3)), (142, rotation(5))),
        ((0, rotation(9)), (260, rotation(4))),
        ((5, rotation(1)), (258, rotation(7))),
        tuple((i, rotation(2, i)) for i in range(50, 190)),
    ):
        yield "replace", edits
        if edits[0][0] == 132:
            yield "replace", ((137, rotation(4)), (137, plan[137]), (137, plan[137]))
        yield "repeat", STATION, 2, 0
        yield "query", 263, 263, 12
        yield full
        yield full

    maximum = (1 << 63) - 1
    for table in (BEFORE, AFTER):
        yield "replace", ((STATION, rotation(4)), (STATION, table))
        yield "repeat", STATION, 8, 0
        for q in (11, 6, 9, 1, 2, 3, 4, 5, 0, 7, 8, 10, 12):
            for count in (0, 1, 4, 5, 6, 9, 17, 32, maximum - q):
                yield "repeat", STATION, count, q
        for laps in range(1, 39):
            yield "repeat", STATION, 5 * laps + 3, 0
        yield "repeat", STATION, maximum, 0
        yield full
        yield "clear",
        yield "repeat", STATION, maximum, 0
        yield full

    # Exceed 2,048 distinct one-step entries, then return to an old key
    # with a changed count and replace the station before reading again.
    for i in range(50, 212):
        yield "repeat", i, 14, i % 13
    yield "repeat", STATION, maximum - 1, 0
    yield "replace", ((STATION, BEFORE),)
    yield "repeat", STATION, maximum - 1, 0
    yield full
    yield "clear",


def same(actual, wanted):
    if type(actual) is not type(wanted):
        return False
    if type(wanted) is tuple:
        return len(actual) == len(wanted) and all(same(a, b) for a, b in zip(actual, wanted))
    return actual == wanted


def verify(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError(f"{where} expected None")
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Summary:
        raise AssertionError(f"{where} invalid answer type or shape")
    actual = reply[0], reply[1].data
    if not same(actual, expected):
        raise AssertionError(f"{where} expected {expected!r}, received {actual!r}")


def check(base, make, program):
    stream = program()
    plan, width, states = next(stream)
    items = tuple(map(Slot, plan))
    data = list(plan)
    args = (items, scan, join, Summary(EMPTY))
    engines = (("original", base(*args, width=width, states=states)),
               ("candidate", make(base, *args, width=width, states=states)))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, request in enumerate(stream, 1):
        op, *arguments = request
        counts[op] += 1
        expected = oracle(data, *request)
        if op == "replace":
            batch = tuple((i, items[i] if plan[i] is t else Slot(t)) for i, t in arguments[0])
            arguments = (batch,)
        for label, engine in engines:
            where = f"{program.__name__} #{number} {label} {op} {request[1:]!r}"
            try:
                reply = getattr(engine, op)(*arguments)
            except Exception as error:
                raise AssertionError(f"{where} failed, expected {expected!r}") from error
            verify(reply, expected, where)
            if expected is not None:
                saved.append((reply, expected, where))
    for reply, expected, where in saved:
        verify(reply, expected, "saved " + where)
    if not same(tuple(item.data for item in items), plan):
        raise AssertionError("initial input changed")
    detail = " ".join(f"{k}={n}" for k, n in counts.items())
    print(program.__name__, detail, f"operations={sum(counts.values())} saved={len(saved)}")


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py interval.py candidate.py")
    for table in (BEFORE, AFTER):
        data = (table,) * (STATION + 1)
        for state in range(13):
            for count in range(28, 33):
                direct = oracle(data, "repeat", STATION, count, state)
                if not same(long_run(table, count, state), direct):
                    raise AssertionError("long repetition formula disagrees with direct accounting")
    base = load("baseline", sys.argv[1]).Interval
    make = load("subject", sys.argv[2]).make
    for program in (ordinary, adversarial):
        check(base, make, program)
    print("PASS for two inventory schedules. Large counts use only the two specified phase tables.")


if __name__ == "__main__":
    main()
