"""An independent packing-line audit for two inspected interval modules."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside the callback contract")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = __repr__ = forbidden


def slot(rule, adjustment):
    # Normal production has six phases. A startup path joins the cycle at 5.
    # Other rules hold the phase, change direction, or use a single phase.
    transitions = ((1, 2, 5, 5, 5, 6, 7, 8, 9, 4, 11, 10),
                   tuple(range(12)),
                   (2, 3, 4, 6, 9, 4, 5, 6, 7, 8, 10, 10),
                   (0,))[rule]
    rates = tuple((5 * q + rule) % 9 - 4 + adjustment for q in range(len(transitions)))
    return Opaque((transitions, rates))


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("scanner requires a nonempty tuple")
    net = area = low = high = 0
    for i, item in enumerate(piece, offset):
        modes, rates = item.value
        net += rates[state]
        if i % 7 == 0:
            net -= 2
        state = modes[state]
        area += net
        low = min(low, net)
        high = max(high, net)
    return state, Opaque((len(piece), net, area, low, high))


def join(left, right):
    n, x, u, a, b = left.value
    m, y, v, c, d = right.value
    return Opaque((n + m, x + y, u + v + m * x, min(a, x + c), max(b, x + d)))


def oracle(data, op, start, stop, state=0):
    # Literal balance history. Every single command in this audit is periodic
    # after three visits, with period dividing six. Nine visits suffice to
    # calculate long repeats by summing an arithmetic progression.
    length = stop if op == "repeat" else stop - start
    indices = [start] * min(length, 9) if op == "repeat" else range(start, stop)
    phases = [state]
    levels = [0]
    for i in indices:
        successor, change = data[i].value
        delta = change[phases[-1]] - (2 if i % 7 == 0 else 0)
        levels.append(levels[-1] + delta)
        phases.append(successor[phases[-1]])
    if length < len(levels):
        return phases[-1], (length, levels[-1], sum(levels), min(levels), max(levels))
    if phases[3] != phases[9]:
        raise AssertionError("test input violates the reference period")
    laps, rest = divmod(length - 3, 6)
    drift = levels[9] - levels[3]
    head, body = levels[:4], levels[4:]
    tail = [v + laps * drift for v in body[:rest]]
    area = sum(head) + laps * sum(body) + 3 * laps * (laps - 1) * drift + sum(tail)
    extrema = head + body + [v + (laps - 1) * drift for v in body] + tail
    final = levels[3 + rest] + laps * drift
    return phases[3 + rest], (length, final, area, min(extrema), max(extrema))


def verify(actual, expected, zero):
    if expected is None:
        if actual is not None:
            raise AssertionError("mutation returned a value")
        return
    if (type(actual) is not tuple or len(actual) != 2 or type(actual[0]) is not int
            or type(actual[1]) is not Opaque):
        raise AssertionError("unexpected reply type")
    fields = actual[1].value
    if type(fields) is not tuple or any(type(x) is not int for x in fields):
        raise AssertionError("unexpected contribution type")
    if (actual[0], fields) != expected:
        raise AssertionError(("expected", expected, "got", (actual[0], fields)))
    if not fields[0] and actual[1] is not zero:
        raise AssertionError("missing supplied identity")


def exercise(name, base, candidate, items, width, states, operations):
    data = list(items)
    zero = Opaque((0, 0, 0, 0, 0))
    args = (items, scan, join, zero)
    engines = (base(*args, width=width, states=states),
               candidate.make(base, *args, width=width, states=states))
    saved = []
    counts = Counter()
    for step, (op, *args) in enumerate(operations, 1):
        counts[op] += 1
        if op == "replace":
            for i, item in args[0]:
                data[i] = item
            expected = None
        elif op == "clear":
            expected = None
        else:
            expected = oracle(data, op, *args)
        for index, engine in enumerate(engines):
            try:
                reply = getattr(engine, op)(*args)
                verify(reply, expected, zero)
            except Exception as exc:
                which = ("original", "candidate")[index]
                raise AssertionError((name, which, step, op)) from exc
            if expected is not None:
                saved.append((step, index, reply, expected))
    del engines, engine
    for step, index, reply, expected in saved:
        try:
            verify(reply, expected, zero)
        except Exception as exc:
            raise AssertionError((name, "saved reply", step, index)) from exc
    print(name, dict(counts), "saved", len(saved))
    return counts


def ordinary():
    yield "query", 0, 65
    yield "replace", ()
    for shift in range(18):
        lo = 2 * shift
        q = shift % 12
        yield "query", lo, lo + 25, q
        yield "repeat", lo + 7, shift % 11, q
        yield "query", lo + 3, 65, q
        if shift % 3 == 0:
            yield "replace", ((lo + 7, slot(shift % 2, 2)), (lo + 8, slot(2, -1)))
        yield "query", lo, lo + 25, q
        if shift in (6, 12):
            yield "clear",
    yield "query", 65, 65, 11


def cycle_challenge(items):
    # Warm several state variants of a clipped tree, then change one atom.
    for q in range(12):
        yield "query", 0, len(items), q
    for lo in range(12):
        yield "query", lo, 66, 11 - lo
    i = 28
    yield "replace", ((i, slot(0, 1)),)
    for q, count in ((0, 5), (4, 6), (0, 5), (0, 7), (0, 8), (0, 9), (3, 6)):
        yield "repeat", i, count, q
    for j in range(132):
        yield "repeat", i, 6 * (j + 1) + 2, 4
    for q in range(12):
        yield "repeat", i, (1 << 63) - 1 - q, q
    yield "replace", ((i, items[i]), (i, slot(2, -3)))
    yield "repeat", i, (1 << 63) - 1, 0
    yield "repeat", i, (1 << 63) - 1, 0
    yield "query", 0, len(items), 7
    for j in range(len(items)):
        yield "repeat", j, 3, j % 12
    yield "repeat", i, (1 << 63) - 1, 0
    yield "clear",
    yield "repeat", i, (1 << 63) - 1, 0


def patch_challenge(items):
    # Alternating complete and partial blocks, including the clipped last leaf.
    n = len(items)
    for lo, hi in ((0, n), (1, n), (3, n - 1), (7, 65), (4, n), (0, 64)):
        yield "query", lo, hi
    for i in range(8):
        yield "replace", ((31, slot(3, i)),)
        yield "query", 1, n
        yield "query", 32, n
        yield "repeat", 31, i
    for i in range(5):
        # A duplicate write and an unchanged object outside the affected block.
        yield "replace", ((31, slot(3, -1)), (28, slot(3, i)),
                          (31, slot(3, 7 - i)), (4, items[4]))
        yield "query", 1, n
        yield "query", 28 if i >= 3 else 32, 64
        yield "query", 1, n
    for i in (0, 66, 33, 27, 64, 65):
        for delta in (-5, -1, 3):
            yield "replace", ((i, slot(3, delta)),)
            yield "query", 0, n
        # Leave a warmed patch and return before the next read. The old
        # exterior now contains an intervening edit at the opposite end.
        yield "replace", ((n - 1 - i if i != 33 else 0, slot(3, 11)),)
        yield "replace", ((i, slot(3, -7)),)
        yield "query", 0, n
        yield "query", 1, n
    yield "replace", tuple((i, slot(3, i)) for i in range(0, n, 4))
    for lo in range(14):
        for hi in range(n - 9, n + 1):
            yield "query", lo, hi
    yield "query", 0, n
    yield "clear",
    yield "query", 0, n


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, path):
    base = load("original_interval", original).Interval
    candidate = load("candidate", path)
    jobs = tuple(slot(i % 3, i % 5 - 2) for i in range(65))
    total = exercise("ordinary", base, candidate, jobs, 7, 12, ordinary())
    phases = tuple(slot(1, i % 5) for i in range(67))
    total += exercise("cycles", base, candidate, phases, 1, 12, cycle_challenge(phases))
    static = tuple(slot(3, i % 7) for i in range(67))
    total += exercise("edits", base, candidate, static, 4, 1, patch_challenge(static))
    print("Checked", sum(total.values()), "operations per engine.", dict(total))
    print("Finite traces only. A changed position can lose its entire repeat history.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
