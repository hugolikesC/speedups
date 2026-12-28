"""Check interval replay and repeated actions against a print-position oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Opaque:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def fail(self, *args):
        raise AssertionError("an opaque value was inspected or modified")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __lt__ = __le__ = fail
    __gt__ = __ge__ = __bool__ = __iter__ = __len__ = __getitem__ = fail


def word(width):
    # A word that would straddle a 48-column line starts on the next line.
    rows = []
    for column in range(48):
        wrap = column + width > 48
        end = width if wrap else column + width
        rows.append((end % 48, int(wrap) + int(end == 48)))
    return Opaque(tuple(rows))


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("bad scan input")
    lines = vertical = 0
    for i, item in enumerate(piece, offset):
        end, step = item.data[state]
        record = (i, state, end, step)
        if i == offset:
            first = record
        state = end
        lines += step
        vertical += lines
    return state, Opaque((len(piece), lines, vertical, first, record))


def join(a, b):
    n, y, total, first, last = a.data
    m, z, more, left, right = b.data
    # Each of the m later positions is displaced by y lines.
    return Opaque((n + m, y + z, total + more + m * y,
                   first if n else left, right if m else last))


def oracle(items, op, args):
    i, bound, state = args
    n = bound if op == "repeat" else bound - i
    if not n:
        return state, (0, 0, 0, None, None)

    # Only the adversarial graph has long requests. From step 48 onwards
    # every state there has period 1, 3 or 17, hence also period 51.
    long = op == "repeat" and n > 99
    events = []
    for j in range(99 if long else n):
        pos = i if op == "repeat" else i + j
        end, step = items[pos].data[state]
        events.append((pos, state, end, step))
        state = end
    if long and state != events[48][1]:
        raise AssertionError("oracle period precondition")
    last = events[48 + (n - 49) % 51] if long else events[-1]

    # A line advance at zero-based step j contributes to n-j positions.
    # For a periodic step, sum its weights at j, j+51, j+102, ...
    lines = vertical = 0
    for j, event in enumerate(events):
        copies = 1 + (n - j - 1) // 51 if long and j >= 48 else 1
        lines += event[3] * copies
        vertical += event[3] * (copies * (n - j) - 51 * copies * (copies - 1) // 2)
    return last[2], (n, lines, vertical, events[0], last)


def same(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
    return x == y


def check(answer, expected, identity, context):
    if expected is None:
        if answer is not None:
            raise AssertionError((context, "mutator must return None"))
        return
    if type(answer) is not tuple or len(answer) != 2 or type(answer[1]) is not Opaque:
        raise AssertionError((context, "invalid reply shape"))
    value = answer[0], answer[1].data
    if not same(value, expected):
        raise AssertionError((context, "expected", expected, "received", value))
    if expected[1][0] == 0 and answer[1] is not identity:
        raise AssertionError((context, "missing supplied identity"))


def exercise(base, make, name, items, operations):
    identity = Opaque((0, 0, 0, None, None))
    args = items, scan, join, identity
    views = (base(*args, width=5, states=48),
             make(base, *args, width=5, states=48))
    values = list(items)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    retained = []
    for t, (op, *args) in enumerate(operations):
        counts[op] += 1
        expected = None
        if op == "replace":
            for pos, item in args[0]:
                values[pos] = item
        elif op != "clear":
            expected = oracle(values, op, args)
        for role, view in zip(("base", "candidate"), views):
            context = (name, t, role, op, args if expected is not None else ())
            try:
                answer = getattr(view, op)(*args)
            except Exception as exc:
                raise AssertionError((context, "unexpected exception")) from exc
            check(answer, expected, identity, context)
            if expected is not None:
                retained.append((answer, expected, context))
    del view, views
    for answer, expected, context in retained:
        check(answer, expected, identity, context)
    print(name, counts, "retained per engine", len(retained) // 2)


def ordinary():
    rng = Random(1)
    items = tuple(word(rng.randrange(1, 13)) for _ in range(73))
    jobs = [("query", 0, 73, 0), ("query", 1, 69, 0),
            ("query", 73, 73, 47), ("repeat", 4, 0, 43), ("replace", ())]
    for t in range(64):
        i, q = rng.randrange(73), rng.randrange(48)
        lo, hi = sorted((rng.randrange(74), rng.randrange(74)))
        count = rng.randrange(1, 96)
        jobs.extend((("query", lo, hi, q), ("repeat", i, count, q)))
        if t % 4 == 0:
            jobs.extend((("replace", ((i, word(3)), (i, word(11)))),
                         ("query", 0, 73, q), ("repeat", i, count, q)))
        if t % 13 == 0:
            jobs.append(("clear",))
    return items, jobs


def adversarial():
    # Main cycle 20..36, an incoming branch through 37..40, a 3-cycle
    # and a self loop. Different entry paths meet a temporary midpoint.
    dst = tuple(range(1, 37)) + (20, 6, 37, 38, 39, 20, 43, 44, 42, 45, 7, 18)
    graph = Opaque(tuple((v, (q * 3 + v) % 11 - 5) for q, v in enumerate(dst)))
    fixed = Opaque(tuple((q, q - 20) for q in range(48)))
    items = (word(7), graph, word(4), graph)
    maximum = (1 << 63) - 1
    jobs = [("repeat", 1, n, s) for s, n in (
        (4, 8), (4, 4), (4, 3), (39, 5), (39, 13), (8, 8), (8, 9),
        (4, 12), (20, maximum), (0, 40), (4, 9), (4, 16), (40, 7))]
    for q in range(48):
        for n in (7, 8, 9, 17, 37, 99, 100, 17 * 65536 + q, maximum - q):
            jobs.append(("repeat", 1, n, q))
    jobs.extend((("query", 0, 4, 6), ("repeat", 3, maximum, 39),
                 ("replace", ((1, graph), (1, fixed))),
                 ("repeat", 1, maximum, 39), ("repeat", 3, maximum, 39),
                 ("query", 0, 4, 6), ("clear",), ("repeat", 1, maximum, 39),
                 ("replace", ((1, graph),)), ("repeat", 1, maximum, 39)))
    return items, jobs


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load("interval_source", base_path).Interval
    make = load("subject", candidate_path).make
    exercise(base, make, "print", *ordinary())
    exercise(base, make, "bridge", *adversarial())
    # Many independent simple walks at different absolute offsets.
    jobs = [("repeat", i, 40, 0) for i in range(206)]
    jobs.extend((("repeat", 0, 40, 0), ("query", 0, 206, 47), ("clear",)))
    exercise(base, make, "pressure", (word(1),) * 206, jobs)
    print("All ordered results matched the independent oracle.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
