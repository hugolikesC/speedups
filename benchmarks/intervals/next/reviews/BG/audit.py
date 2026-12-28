"""Check ordered label layout with a linear oracle and closed-form runs."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def reject(self, *args):
        raise AssertionError("opaque value observed or modified")

    __setattr__ = __delattr__ = __bool__ = __iter__ = __repr__ = reject
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = reject


def callbacks(cap):
    def scan(piece, offset, used):
        if type(piece) is not tuple or not piece:
            raise AssertionError("scanner needs a nonempty tuple")
        height = weighted = breaks = page_sum = 0
        marks = []
        for i, item in enumerate(piece, offset):
            h = item.value
            turn = cap > 0 and used + h > cap
            if turn:
                used = 0
                breaks += 1
            if cap:
                used += h
            page_sum += breaks
            height += h
            weighted += (i + 1) * h
            marks.append((i, h, used, turn))
        return used, Box((len(piece), height, weighted, breaks, page_sum,
                          tuple(marks[:2]), tuple(marks[-2:])))

    def join(a, b):
        n, h, w, p, s, head, tail = a.value
        m, k, v, q, t, first, last = b.value
        return Box((n + m, h + k, w + v, p + q, s + t + p * m,
                    (head + first)[:2], (tail + last)[-2:]))

    return scan, join, Box((0, 0, 0, 0, 0, (), ()))


def linear(cap, used, rows):
    room = cap - used
    marks = []
    for i, h in rows:
        turn = cap > 0 and h > room
        if cap:
            room = (cap if turn else room) - h
        marks.append((i, h, cap - room, turn))
    n = len(marks)
    # Each page break raises the page number of every remaining label.
    tails = [n - j for j, mark in enumerate(marks) if mark[3]]
    return cap - room, (n, sum(r[1] for r in marks),
                        sum((r[0] + 1) * r[1] for r in marks),
                        len(tails), sum(tails), tuple(marks[:2]), tuple(marks[-2:]))


def identical(cap, used, pos, h, count):
    # First fill the remaining space. Subsequent pages take equal-size groups.
    lead = (cap - used) // h
    size = cap // h
    full, rest = divmod(max(0, count - lead), size)
    pages = full + (rest != 0)
    page_sum = size * full * (full + 1) // 2 + rest * (full + 1)

    def mark(j):
        if j < lead:
            return pos, h, used + (j + 1) * h, False
        slot = (j - lead) % size
        return pos, h, (slot + 1) * h, slot == 0

    head = tuple(mark(j) for j in range(min(2, count)))
    tail = tuple(mark(j) for j in range(max(0, count - 2), count))
    return (tail[-1][2] if tail else used), (
        count, count * h, count * h * (pos + 1), pages, page_sum, head, tail)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def verify(answer, want, identity, context):
    if want is None:
        if answer is not None:
            raise AssertionError((context, "mutator did not return None"))
        return
    if type(answer) is not tuple or len(answer) != 2 or type(answer[1]) is not Box:
        raise AssertionError((context, "wrong answer type"))
    actual = answer[0], answer[1].value
    if not same(actual, want):
        raise AssertionError((context, "expected", want, "got", actual))
    if not want[1][0] and answer[1] is not identity:
        raise AssertionError((context, "empty answer lost its identity"))


def run(base, candidate, name, raw, cap, width, operations):
    # Equal-height positions share the same opaque object.
    pool = tuple(Box(i) for i in range(1 + max(64, cap)))
    data = tuple(pool[h] for h in raw)
    scan, join, identity = callbacks(cap)
    args = (data, scan, join, identity)
    opts = dict(width=width, states=cap + 1)
    engines = (base(*args, **opts), candidate.make(base, *args, **opts))
    current = list(raw)
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for number, op in enumerate(operations, 1):
        method, *params = op
        counts[method] += 1
        want = None
        if method == "replace":
            for i, h in params[0]:
                current[i] = h
            params = (tuple((i, pool[h]) for i, h in params[0]),)
        elif method != "clear":
            i, k = params[:2]
            state = params[2] if len(params) == 3 else 0
            if method == "query":
                want = linear(cap, state, enumerate(current[i:k], i))
            elif k <= 128:
                want = linear(cap, state, ((i, current[i]) for _ in range(k)))
                if cap and not same(want, identical(cap, state, i, current[i], k)):
                    raise AssertionError((name, number, "oracle disagreement"))
            else:
                want = identical(cap, state, i, current[i], k)
        for role, engine in zip(("base", "candidate"), engines):
            where = name, number, role, op
            answer = getattr(engine, method)(*params)
            verify(answer, want, identity, where)
            if want is not None:
                saved.append((answer, want, where))
    del engines, engine
    if tuple(x.value for x in data) != raw:
        raise AssertionError((name, "initial items changed"))
    for answer, want, where in saved:
        verify(answer, want, identity, where)
    print(name, sum(counts.values()), counts, "saved replies", len(saved))


def ordinary(rng, n):
    yield "query", 0, n
    for t in range(18):
        i = rng.randrange(10, n - 10)
        lo, hi = i - 10, min(n, i + rng.randrange(8, 100))
        yield "query", lo, hi, t
        yield "repeat", i, rng.randrange(1, 81), t
        yield "replace", ((i, rng.randrange(1, 40)), (i + 1, 9))
        yield "query", lo, hi, t
        yield "query", i, n
        if t % 6 == 5:
            yield "clear",
    yield "replace", ()
    yield "query", n, n, 63


def boundaries():
    yield "replace", ((258, 17),)
    # Fill a 64-key bucket, then start its next generation just before a seam.
    for q in range(64):
        yield "query", 0, 1, q
    yield "query", 63, 127, 64
    yield "replace", ((126, 5), (126, 21))
    yield "query", 63, 127, 64
    for pos in (63, 64, 127, 128, 255, 256):
        for stage in range(2):
            for lo, hi in ((0, 259), (2, 257), (63, 128), (63, 129),
                           (64, 129), (66, 130), (126, 259), (127, 258)):
                yield "query", lo, hi, 13
            if not stage:
                yield "replace", ((pos, 27), (pos, 3), (pos, 11))
    yield "replace", ((127, 7), (128, 7))
    yield "repeat", 127, 97, 7
    for q in (14, 63, 0, 1, 64, 49, 38, 35, 7, 56, 21):
        for count in (0, 1, 4, 5, 7, 8, 9, 10, 18, 37, 100, 101, (1 << 63) - 1):
            yield "repeat", 127, count, q
    yield "repeat", 128, 37, 35
    yield "replace", ((127, 17), (127, 8))
    for pos in (127, 128):
        yield "repeat", pos, 37, 35
        yield "repeat", pos, (1 << 61) + 3, 64
    yield "clear",
    yield "repeat", 127, 37, 35
    yield "query", 63, 127, 64


def roll():
    for pos in (7, 8, 15, 16, 31, 32, 63, 64):
        yield "query", 3, 69
        yield "query", pos - 4, pos + 4
        yield "replace", ((pos, 31), (pos, 13))
        yield "query", 4, 69
        yield "query", pos - 4, pos + 4
        yield "repeat", pos, 39
    yield "clear",
    yield "query", 0, 69


def turnover():
    yield "replace", ((0, 6),)
    for tile in range(65):
        start = 64 * tile + 1
        yield "query", start, start + 64
    yield "replace", ((64, 21), (64, 9))
    yield "query", 1, 65

    # With height 7 on a 63-row page the cycle is anchored at 35.
    # Occupancy 1 reaches 7 after nine labels, then 35 after four more.
    yield "repeat", 17, 100, 35
    for n in (13, 12, 14, (1 << 63) - 1):
        yield "repeat", 17, n, 1
    for i in range(128):
        yield "repeat", i + 128, 1, 0
    yield "repeat", 17, 13, 1
    yield "repeat", 17, (1 << 63) - 1, 1
    yield "replace", ((17, 7), (17, 5))
    yield "repeat", 17, 13, 1
    yield "clear",
    yield "query", 1, 65


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, target):
    base = load("original", original).Interval
    candidate = load("candidate", target)
    rng = Random(1)
    data = tuple(rng.randrange(1, 25) for _ in range(173))
    run(base, candidate, "catalog", data, 63, 23, ordinary(rng, len(data)))
    run(base, candidate, "boundaries", (7,) * 259, 64, 65, boundaries())
    run(base, candidate, "roll", (9,) * 69, 0, 7, roll())
    run(base, candidate, "turnover", (7,) * 4161, 63, 96, turnover())
    run(base, candidate, "empty", (), 1, 1,
        (("query", 0, 0), ("clear",), ("replace", ()), ("query", 0, 0, 1)))
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
