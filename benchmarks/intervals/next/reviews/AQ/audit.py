"""Audit an interval implementation against independent production queue totals."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Box:
    """An immutable item or contribution with no value protocols for the engine."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque object")

    __eq__ = __ne__ = __bool__ = __repr__ = __setattr__ = __delattr__ = forbidden


# The first three jobs have startup overhead. Five steady phases then recur.
EXTRA = (9, 6, 3, 0, 0, 1, 0, 4)


def scanner(cycling):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError("invalid scan piece")
        work = flow = 0
        for slot, item in enumerate(piece, offset):
            work += item.value + slot % 11
            if cycling:
                work += EXTRA[state]
                if item.value == 0:  # A cleanout restarts the setup sequence.
                    state = 0
                else:
                    state = 3 if state == 7 else state + 1
            flow += work
        return state, Box((len(piece), work, flow))
    return scan


def join(a, b):
    n, work, flow = a.value
    m, more, extra = b.value
    return Box((n + m, work + more, flow + extra + m * work))


def phase(start, steps):
    t = start + steps
    return t if t < 3 else 3 + (t - 3) % 5


def expected(items, cycling, op, args):
    start, bound, state = args
    n = bound - start if op == "query" else bound
    end = phase(state, n) if cycling else 0
    if op == "query" or n <= 64:
        # Sum each job's contribution to all later completion times.
        work = flow = 0
        origin = 0
        for j in range(n):
            slot = start + j if op == "query" else start
            value = items[slot] + slot % 11
            if cycling:
                value += EXTRA[phase(state, j - origin)]
                if items[slot] == 0:
                    state, origin = 0, j + 1
            work += value
            flow += (n - j) * value
        end = phase(state, n - origin) if cycling else 0
    else:
        # Closed form for this machine. Each recurring surcharge occurs
        # at an arithmetic progression of job indices five positions apart.
        value = items[start] + start % 11
        work = n * value
        flow = value * n * (n + 1) // 2
        if cycling and items[start] == 0:
            end = 0
            work += EXTRA[state] + (n - 1) * EXTRA[0]
            flow += n * EXTRA[state] + n * (n - 1) // 2 * EXTRA[0]
        elif cycling:
            transient = max(0, 3 - state)
            for j in range(transient + 5):
                t = 1 if j < transient else 1 + (n - 1 - j) // 5
                extra = EXTRA[phase(state, j)]
                work += t * extra
                flow += extra * (t * (n - j) - 5 * t * (t - 1) // 2)
    return end, (n, work, flow)


def verify(value, reference, context):
    if reference is None:
        if value is not None:
            raise AssertionError((context, "mutator must return None"))
        return
    if not (type(value) is tuple and len(value) == 2 and
            type(value[0]) is int and type(value[1]) is Box):
        raise AssertionError((context, "invalid outer types"))
    fields = value[1].value
    if type(fields) is not tuple or any(type(x) is not int for x in fields):
        raise AssertionError((context, "invalid contribution types"))
    got = value[0], fields
    if got != reference:
        raise AssertionError((context, "expected", reference, "received", got))


def ordinary():
    yield "query", (0, 29, 0)
    yield "query", (1, 28, 2)
    yield "query", (7, 7, 6)
    yield "repeat", (7, 0, 4)
    # Establish the cycle at phase 6. An incoming path joins at phase 3
    # before reaching that anchor. Ask for shorter and longer prefixes.
    for count, state in ((2, 6), (5, 6), (3, 0), (4, 0), (2, 0), (6, 0), (9, 0)):
        yield "repeat", (7, count, state)
    for k in (63, 64, 65, 127, 128, 129, 64):
        for state in range(8):
            yield "repeat", (7, 5 * k + 6 - state, state)
    yield "repeat", (7, (1 << 63) - 1, 5)
    # Change the entry phase of every later block without editing them.
    yield "query", (0, 29, 2)
    yield "replace", (((2, 0),),)
    yield "query", (0, 29, 2)
    yield "repeat", (2, (1 << 63) - 1, 7)
    yield "replace", (((2, 14),),)
    yield "query", (0, 29, 2)
    for i in range(16):
        yield "query", (i, 29 - i // 2, i % 8)
        yield "replace", (((7, i + 2), (28, i + 8), (7, 29 - i)),)
        yield "repeat", (7, 321, i % 8)
        yield "query", (0, 29, i % 8)
        if i % 5 == 1:
            yield "clear", ()
    yield "replace", ((),)
    yield "query", (28, 29, 7)


def crossings():
    # All sixteen ranges share the same fourteen full blocks. Change the
    # partial edges to avoid hitting only the exact answer cache.
    for left in range(4):
        for right in range(4):
            yield "query", (36 - left, 92 + right, 0)


def adverse():
    yield "query", (0, 139, 0)
    yield from crossings()
    for changes in (((39, 90), (88, 91)), ((63, 51), (64, 52), (63, 74)),
                    ((35, 56), (92, 57), (138, 58))):
        yield "replace", (changes,)
        yield from crossings()
        yield "query", (0, 139, 0)
    yield "replace", (tuple((i, i + 9) for i in range(0, 139, 8)),)
    yield "query", (0, 139, 0)
    yield "replace", (((138, 1),),)
    yield "query", (0, 139, 0)
    yield "clear", ()
    # Roll both recent caches. Promote one entry, leave another cold,
    # then change both and request the very same keys.
    for i in range(129):
        yield "query", (i, i + 1, 0)
        yield "repeat", (i, 11, 0)
    yield "query", (0, 1, 0)
    yield "repeat", (0, 11, 0)
    yield "replace", (((0, 22), (5, 67), (0, 71)),)
    for i in (0, 5, 128, 138):
        yield "query", (i, i + 1, 0)
        yield "repeat", (i, 11, 0)
    yield "query", (0, 139, 0)


def audit(base, make, name, n, cycling, stream):
    items = [1 + (i * 17 + 3) % 23 for i in range(n)]
    data = tuple(map(Box, items))
    args = data, scanner(cycling), join, Box((0, 0, 0))
    kwargs = dict(states=8 if cycling else 1, width=4)
    engines = (("original", base(*args, **kwargs)),
               ("candidate", make(base, *args, **kwargs)))
    counts = Counter()
    saved = []
    for step, (op, values) in enumerate(stream, 1):
        counts[op] += 1
        call = values
        if op == "replace":
            call = (tuple((i, Box(x)) for i, x in values[0]),)
            for i, x in values[0]:
                items[i] = x
            ref = None
        elif op == "clear":
            ref = None
        else:
            ref = expected(items, cycling, op, values)
        for source, engine in engines:
            context = (source, name, step, op, values)
            try:
                result = getattr(engine, op)(*call)
            except Exception as error:
                raise AssertionError((context, "call raised")) from error
            verify(result, ref, context)
            if ref is not None:
                saved.append((result, ref, context))
    del engine, engines
    for old, ref, context in saved:
        verify(old, ref, ("retained", context))
    print(name, dict(counts), "per engine, retained answers checked", len(saved))


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply interval.py and candidate.py in that order")
    original = load("original", sys.argv[1])
    candidate = load("evaluated", sys.argv[2])
    audit(original.Interval, candidate.make, "ordinary", 29, True, ordinary())
    audit(original.Interval, candidate.make, "adverse", 139, False, adverse())
    print("Both streams matched the queue oracle.")
