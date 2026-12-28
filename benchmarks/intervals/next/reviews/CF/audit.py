"""Check editable conveyor routing against independent chronological replay."""

import importlib.util
import sys


class Opaque:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque value")

    __setattr__ = __delattr__ = __bool__ = forbidden
    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden


class Gate(Opaque):
    __slots__ = ()


class Report(Opaque):
    __slots__ = ()


KEEP = 40
EMPTY = Report((0, 0, 0, (), ()))


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int:
        raise AssertionError("invalid scan span")
    elapsed = arrivals = 0
    trace = []
    for pos, gate in enumerate(piece, offset):
        if type(gate) is not Gate or type(state) is not int:
            raise AssertionError("invalid gate or lane")
        exits, delay, priority = gate.data
        out = exits[state]
        elapsed += delay + pos % 7 + abs(out - state)
        arrivals += elapsed
        trace.append((pos, state, out, priority))
        state = out
    return state, Report((len(piece), elapsed, arrivals,
                          tuple(trace[:KEEP]), tuple(trace[-KEEP:])))


def join(left, right):
    n, a, x, first, last = left.data
    m, b, y, head, tail = right.data
    return Report((n + m, a + b, x + y + a * m,
                   (first + head)[:KEEP], (last + tail)[-KEEP:]))


def long_ring(gate, pos, count, lane):
    # One specific, known rotation. Each starting lane recurs every s visits.
    exits, delay, priority = gate
    s = len(exits)
    if exits != tuple(range(1, s)) + (0,) or count < max(s, KEEP):
        raise AssertionError("closed form used outside its domain")

    def record(k):
        return pos, (lane + k) % s, (lane + k + 1) % s, priority

    elapsed = arrivals = 0
    for k in range(s):
        visits = (count - 1 - k) // s + 1
        cost = delay + pos % 7 + (s - 1 if (lane + k) % s == s - 1 else 1)
        elapsed += visits * cost
        # Each delay contributes to this arrival and every later one.
        arrivals += cost * (visits * (count - k) - s * visits * (visits - 1) // 2)
    first = tuple(map(record, range(KEEP)))
    last = tuple(map(record, range(count - KEEP, count)))
    return (lane + count) % s, (count, elapsed, arrivals, first, last)


def reference(data, method, args):
    if method == "replace":
        for pos, gate in args[0]:
            data[pos] = gate.data
        return None
    if method == "clear":
        return None
    a, b = args[:2]
    lane = args[2] if len(args) == 3 else 0
    if method == "query":
        indices = range(a, b)
    elif method == "repeat":
        if b > 1024:
            return long_ring(data[a], a, b, lane)
        indices = (a,) * b
    else:
        raise AssertionError(method)

    trace = []
    costs = []
    for i in indices:
        exits, delay, priority = data[i]
        before = lane
        lane = exits[before]
        trace.append((i, before, lane, priority))
        costs.append(delay + i % 7 + abs(before - lane))
    n = len(costs)
    arrivals = sum((n - k) * cost for k, cost in enumerate(costs))
    return lane, (n, sum(costs), arrivals, tuple(trace[:KEEP]), tuple(trace[-KEEP:]))


def exact(actual, expected, where):
    if type(actual) is not type(expected):
        raise AssertionError(f"{where} got {type(actual)}, expected {type(expected)}")
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError(f"{where} length {len(actual)}, expected {len(expected)}")
        for i, (x, y) in enumerate(zip(actual, expected)):
            exact(x, y, f"{where}[{i}]")
    elif actual != expected:
        raise AssertionError(f"{where} got {actual!r}, expected {expected!r}")


def verify(result, expected, where):
    if expected is None:
        exact(result, None, where)
        return
    if type(result) is not tuple or len(result) != 2 or type(result[1]) is not Report:
        raise AssertionError(f"{where} expected a plain pair with a Report")
    if not expected[1][0] and result[1] is not EMPTY:
        raise AssertionError(f"{where} lost supplied identity")
    exact((result[0], result[1].data), expected, where)


def ordinary(items):
    n = len(items)
    yield "query", 0, n
    yield "replace", ()
    for wave in range(12):
        begin = (wave * 7) % 23
        lane = wave % 6
        pos = begin + 8
        yield "query", begin, begin + 25, lane
        yield "query", 0, n, lane
        yield "repeat", pos, 3
        yield "repeat", pos, 17, lane
        yield "query", begin + 3, pos, lane
        yield "replace", ((pos, items[0]), (pos + 1, items[3]), (pos, items[2]))
        yield "repeat", pos, 17, lane
        yield "query", begin, begin + 25, lane
        yield "query", begin, begin + 25, lane
        yield "query", pos, pos, lane
        yield "repeat", pos, 0, lane
        if wave % 4 == 3:
            yield "clear",
            yield "query", 0, n
    yield "clear",


def adverse(items):
    n = len(items)
    last = n - 1
    # Change the entry lane of the same spans before editing inside them.
    for lane in (0, 1, 2, 3, 65, 66):
        yield "query", 0, n, lane
        yield "query", 1, last - 1, lane
        yield "query", 40, 70, lane
    # Each gate has the same object but a different absolute position.
    # A full ring at every position exceeds 4,096 stored one-step entries.
    for i in range(n):
        yield "repeat", i, 68, 0
    for k in range(20):
        yield "repeat", last, (1 << 63) - 1 - 67 * k, k
    yield "repeat", 0, 69, 1
    yield "repeat", last, 68, 0
    # A tail of 28 transitions enters a 33-cycle one step past anchor 0.
    # Other lanes form a disconnected 5-cycle and a fixed point.
    routes = (tuple(range(1, 33)) + (0,) + tuple(range(34, 61)) + (1,)
              + (62, 63, 64, 65, 61, 66))
    diverter = Gate((routes, 11, True))
    yield "replace", ((last, diverter), (last, items[0]), (last, diverter))
    yield "repeat", last, 68, 0
    yield "repeat", last, 57, 33
    yield "repeat", last, 68, 33
    for lane in (33, 34, 1, 32, 60, 61, 65, 66):
        for count in (0, 1, 27, 28, 32, 33, 58, 59, 60, 61, 66, 67, 68, 93, 101):
            yield "repeat", last, count, lane
    for lane in range(67):
        yield "repeat", last, 68 + lane % 3, lane
    for pos in (44, 59, 69, 70, 0, 39):
        yield "query", 0, n, 3
        yield "query", 0, n, 4
        yield "query", 40, 70, 6
        yield "replace", ((pos, diverter), (pos, diverter))
        yield "query", 0, n, 4
        yield "query", 40, 70, 6
        yield "query", 1, last, 3
        yield "repeat", pos, 68, 0
    yield "replace", tuple((i, Gate((routes, 2, False))) for i in range(0, n, 5))
    yield "query", 0, n, 4
    yield "repeat", last, 68, 0
    yield "clear",
    yield "repeat", last, 68, 0
    yield "query", 0, n, 4
    yield "query", n, n, 66
    yield "clear",


def run(base, candidate, scenario, items, states, width):
    params = items, scan, join, EMPTY
    engines = (("original", base(*params, width=width, states=states)),
               ("candidate", candidate.make(base, *params, width=width, states=states)))
    data = [item.data for item in items]
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, (method, *args) in enumerate(scenario(items), 1):
        counts[method] += 1
        expected = reference(data, method, args)
        for name, engine in engines:
            detail = args if method != "replace" else [i for i, _ in args[0]]
            where = f"{scenario.__name__} step {step} {name}.{method} {detail}"
            try:
                result = getattr(engine, method)(*args)
            except Exception as exc:
                raise AssertionError(f"{where} raised {type(exc).__name__}") from exc
            verify(result, expected, where)
            if expected is not None:
                saved.append((result, expected, where))
    for result, expected, where in saved:
        verify(result, expected, "saved " + where)
    print(scenario.__name__, sum(counts.values()), "operations per engine", counts,
          len(saved), "saved replies rechecked across both engines")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage  audit.py interval.py candidate.py")
    base = load("original", sys.argv[1]).Interval
    candidate = load("candidate", sys.argv[2])
    stations = (Gate(((1, 2, 3, 4, 5, 0), 3, False)),
                Gate(((0, 0, 2, 2, 4, 4), 5, True)),
                Gate(((2, 3, 4, 5, 0, 1), 2, False)),
                Gate(((5, 4, 3, 2, 1, 0), 6, True)))
    run(base, candidate, ordinary, stations * 12, 6, 4)
    ring = Gate((tuple(range(1, 67)) + (0,), 4, False))
    # Validate the arithmetic oracle where full replay is also inexpensive.
    for lane in (0, 1, 66):
        for count in (67, 68, 134, 1024):
            exact(long_ring(ring.data, 70, count, lane),
                  reference([ring.data] * 71, "repeat", (70, count, lane)),
                  f"ring oracle {count} visits from lane {lane}")
    print("12 rotation formula checks against direct replay passed")
    run(base, candidate, adverse, (ring,) * 71, 67, 5)
    print("PASS for both streams. Huge counts cover only a known rotation.")


if __name__ == "__main__":
    main()
