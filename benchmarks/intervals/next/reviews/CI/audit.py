"""Check two trusted interval implementations against a text preview oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque value")

    __eq__ = __ne__ = __lt__ = __gt__ = __bool__ = __setattr__ = __delattr__ = forbidden


def callbacks(columns, keep):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and type(offset) is int
        trace = []
        breaks = moment = 0
        for pos, item in enumerate(piece, offset):
            ch = item.payload
            dest = state + 1
            if ch == "\t":
                dest = (state // 4 + 1) * 4
            elif ch == "\n":
                dest = columns
            wrap = dest == columns
            if wrap:
                breaks += 1
                moment += pos - offset + 1
            trace.append((pos, ch, state, wrap))
            state = 0 if wrap else dest
        return state, Opaque((len(piece), breaks, moment,
                              tuple(trace[:keep]), tuple(trace[-keep:])))

    def join(left, right):
        n, lines, score, head, tail = left.payload
        m, more, extra, front, back = right.payload
        return Opaque((n + m, lines + more, score + extra + n * more,
                       (head + front)[:keep], (tail + back)[-keep:]))

    return scan, join, Opaque((0, 0, 0, (), ()))


def range_oracle(text, a, b, q, columns, keep):
    trace = []
    breaks = []
    for pos in range(a, b):
        ch = text[pos]
        before = q
        if ch == "\n":
            q = 0
        else:
            q = (q + (4 - q % 4 if ch == "\t" else 1)) % columns
        if q == 0:
            breaks.append(len(trace) + 1)
        trace.append((pos, ch, before, q == 0))
    return q, (len(trace), len(breaks), sum(breaks),
               tuple(trace[:keep]), tuple(trace[-keep:]))


def repeat_oracle(text, index, n, q, columns, keep):
    # A tab visits the next four-column stop, even from an unaligned start.
    ch = text[index]
    unit = columns if ch == "\n" else 4 if ch == "\t" else 1
    period, start = columns // unit, q // unit

    def column(t):
        return q if t == 0 else (start + t) % period * unit

    def token(t):
        return index, ch, column(t), column(t + 1) == 0

    count = (start + n) // period
    moment = count * (period - start) + period * count * (count - 1) // 2
    first = tuple(token(i) for i in range(min(n, keep)))
    last = tuple(token(i) for i in range(max(0, n - keep), n))
    return column(n), (n, count, moment, first, last)


def typed(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(typed(x, y) for x, y in zip(a, b))
    return a == b


def verify(reply, expected, context):
    if expected is None:
        if reply is not None:
            raise AssertionError((context, "expected None"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError((context, "invalid response type"))
    actual = reply[0], reply[1].payload
    if not typed(actual, expected):
        raise AssertionError((context, "expected", expected, "received", actual))


def exercise(base, make, name, text, width, columns, keep, operations):
    raw = list(text)
    boxes = {ch: Opaque(ch) for ch in dict.fromkeys(text + "xy\n\t")}
    scan, join, identity = callbacks(columns, keep)
    args = (tuple(boxes[ch] for ch in text), scan, join, identity)
    engines = (base(*args, width=width, states=columns),
               make(base, *args, width=width, states=columns))
    saved = []
    counts = dict.fromkeys(("query", "repeat", "replace", "clear"), 0)
    for number, (op, *params) in enumerate(operations, 1):
        counts[op] += 1
        args = params
        if op == "query":
            expected = range_oracle(raw, *params, columns, keep)
        elif op == "repeat":
            expected = repeat_oracle(raw, *params, columns, keep)
        else:
            expected = None
            if op == "replace":
                args = (tuple((i, boxes[ch]) for i, ch in params[0]),)
                for i, ch in params[0]:
                    raw[i] = ch
        for role, engine in zip(("reference", "candidate"), engines):
            context = name, role, number, op, params
            answer = getattr(engine, op)(*args)
            verify(answer, expected, context)
            if expected is not None:
                if not expected[1][0] and answer[1] is not identity:
                    raise AssertionError((context, "did not preserve empty identity"))
                saved.append((answer, expected, context))
    print(name, counts)
    return saved


def ordinary(seed, n):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    for turn in range(18):
        lo, q = pick(n - 50), pick(16)
        hi = lo + 36 + pick(14)
        pos = lo + pick(hi - lo)
        run = pick(30)
        yield "query", lo, hi, q
        yield "query", lo + 1, hi, q
        yield "repeat", pos, run, q
        yield "replace", ((pos, "xy\t\n"[pick(4)]),)
        yield "query", lo, hi, q
        yield "repeat", pos, run, q
        yield "query", 0, n, q
        if turn % 6 == 5:
            yield "clear",


def repairs():
    # A coarse root, nearby partial reads and an incomplete last block.
    yield "query", 0, 113, 0
    yield "query", 1, 96, 0
    yield "query", 0, 96, 0
    yield "replace", ((7, "\t"),)
    yield "replace", ((109, "\n"), (109, "y"), (109, "\t"))
    yield "replace", ((111, "y"),)
    for i, p in enumerate((0, 4, 5, 39, 40, 79, 80, 110, 112)):
        yield "query", 0, 113, 0
        yield "query", 0, 96, 0
        yield "query", 1, 97, 0
        yield "repeat", p, 41, 3
        yield "replace", ((p, "y"), (7, "x"), (p, "\t"), (p, "\t"))
        yield "repeat", p, 41, 3
        yield "query", 0, 113, 1 + i
        yield "query", 0, 113, 0
    yield "replace", tuple((i, "\n") for i in range(0, 113, 5))
    yield "replace", ()
    yield "query", 113, 113, 15
    yield "query", 0, 113, 0
    yield "clear",
    yield "query", 0, 113, 0


def trajectories():
    # Many rotations of one cycle cross the path budget. Then edit the
    # repeated index and revisit an earlier exact key.
    for start in range(32):
        yield "repeat", 1, 128, start
    yield "repeat", 1, 128, 0
    yield "replace", ((1, "\n"), (1, "\t"))
    yield "repeat", 1, 128, 0
    yield "query", 0, 3, 3
    for count in (0, 1, 31, 32, 33, 34, 65, 66, 2**40 + 39, 2**63 - 1, 7):
        yield "repeat", 1, count, 3
    for start in range(128):
        yield "query", 0, 3, start
    yield "repeat", 1, 2**63 - 1, 3
    yield "clear",
    yield "repeat", 1, 2**63 - 1, 3
    yield "repeat", 2, 2**63 - 1, 127


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("reference", original).Interval
    make = load("candidate", candidate).make
    saved = []
    text = "oak\t12\tshelf\nbirch\t8\tpanel\n" * 4
    for seed in (1, 2):
        saved.extend(exercise(base, make, f"preview-{seed}", text, 7, 16, 128,
                              ordinary(seed, len(text))))
    saved.extend(exercise(base, make, "repairs", "x" * 113, 5, 16, 128, repairs()))
    saved.extend(exercise(base, make, "cycles", "xx\n", 1, 128, 128, trajectories()))
    empty = (("query", 0, 0, 2), ("replace", ()), ("clear",), ("query", 0, 0, 3))
    saved.extend(exercise(base, make, "empty", "", 4, 4, 1, empty))
    for answer, expected, context in reversed(saved):
        verify(answer, expected, context)
    print(len(saved), "saved replies rechecked")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
