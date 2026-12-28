"""Audit ordered interval operations on editable, fixed-width text strips."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


WIDTH = 11


class Opaque:
    __slots__ = ("data",)

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside the callback contract")

    __setattr__ = __delattr__ = __bool__ = __eq__ = __lt__ = forbidden
    __hash__ = __len__ = __iter__ = __repr__ = forbidden


def lay_out(piece, offset, used):
    assert type(piece) is tuple and piece
    trace = []
    for i, token in enumerate(piece, offset):
        wrap = used + token.data > WIDTH
        if wrap:
            used = 0
        trace.append((i, used, token.data, wrap))
        used += token.data
    return used, Opaque(tuple(trace))


def concatenate(left, right):
    return Opaque(left.data + right.data)


def summarize(piece, offset, used):
    state, trace = lay_out(piece, offset, used)
    breaks = [j for j, record in enumerate(trace.data) if record[3]]
    return state, Opaque((len(piece), len(breaks), sum(breaks),
                          sum(j + offset for j in breaks)))


def combine(left, right):
    n, b, w, i = left.data
    m, c, v, j = right.data
    return Opaque((n + m, b + c, w + v + n * c, i + j))


def replay(widths, action):
    op, a, b, state = action
    positions = range(a, b) if op == "query" else (a,) * b
    remaining = WIDTH - state
    output = []
    for i in positions:
        size = widths[i]
        overflow = remaining < size
        if overflow:
            remaining = WIDTH
        output.append((i, WIDTH - remaining, size, overflow))
        remaining -= size
    return WIDTH - remaining, tuple(output)


def repeated_line(widths, action):
    # Direct line geometry, independent of the engine's transition graph.
    _, index, count, start = action
    size = widths[index]
    first = (WIDTH - start) // size
    if count <= first:
        return start + count * size, (count, 0, 0, 0)
    per_line = WIDTH // size
    full, extra = divmod(count - first - 1, per_line)
    breaks = full + 1
    positions = first * breaks + per_line * full * breaks // 2
    return (extra + 1) * size, (count, breaks, positions, index * breaks)


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            same(a, b) for a, b in zip(actual, expected))
    return actual == expected


def verify(reply, want, where):
    if want is None:
        if reply is not None:
            raise AssertionError((where, "mutator must return None"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError((where, "invalid reply shape or contribution type"))
    plain = reply[0], reply[1].data
    if not same(plain, want):
        raise AssertionError((where, "expected", want, "received", plain))


def exercise(base, make, title, initial, block, actions, compact=False):
    pool = tuple(Opaque(i) for i in range(WIDTH + 1))
    items = tuple(pool[x] for x in initial)
    widths = list(initial)
    args = ((items, summarize, combine, Opaque((0, 0, 0, 0))) if compact
            else (items, lay_out, concatenate, Opaque(())))
    engines = (base(*args, width=block, states=WIDTH + 1),
               make(base, *args, width=block, states=WIDTH + 1))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, action in enumerate(actions, 1):
        op, *params = action
        counts[op] += 1
        want = None
        if op == "replace":
            params = [tuple((i, pool[w]) for i, w in params[0])]
            for i, w in action[1]:
                widths[i] = w
        elif op != "clear":
            want = repeated_line(widths, action) if compact else replay(widths, action)
        for name, engine in zip(("base", "candidate"), engines):
            where = title, number, name, action
            reply = getattr(engine, op)(*params)
            verify(reply, want, where)
            if want is not None:
                saved.append((reply, want, where))
    del engine, engines
    for reply, want, where in saved:
        verify(reply, want, where)
    assert tuple(item.data for item in items) == initial
    print(title, counts, "saved checks", len(saved))


def editing():
    rng = Random(1)
    for edit in range(24):
        start = rng.randrange(27)
        i = start + rng.randrange(12)
        yield "query", start, start + 15, rng.randrange(WIDTH + 1)
        yield "repeat", i, rng.randrange(13), rng.randrange(WIDTH + 1)
        yield "replace", ((i, rng.randrange(1, 9)),)
        yield "query", 0, 43, 0
        if edit % 8 == 7:
            yield "clear",


def windows():
    yield "query", 0, 73, 0
    yield "replace", ()
    yield "query", 73, 73, WIDTH
    # End edits, a subset, wider windows, then two entirely new blocks.
    for step, edits in enumerate((
        ((72, 4), (0, 2)), ((0, 5), (72, 6)), ((0, 7),),
        ((0, 1), (0, 9), (72, 4)), ((1, 4), (71, 8)),
        ((0, 2), (72, 2)), ((9, 5), (61, 3)), ((61, 2), (9, 6)),
        ((9, 8), (9, 7)), ((8, 9), (62, 3)),
        tuple((7 * i, i + 3) for i in range(6)), ((72, 3),), ((72, 7),)
    )):
        i = edits[0][0]
        yield "repeat", i, 17, 2
        yield "replace", edits
        yield "repeat", i, 17, 2
        yield "query", 0, 73, 0
        yield "query", 1, 72, 8
        yield "query", 0, 73, WIDTH
        if step in (2, 8):
            # Rotate tree states and evict exact answers while gaps are active.
            for j in range(75):
                yield "query", j % 13, 73 - j // 13, j % 12
        if step == 10:
            # First rebuild a partial range after changing six of eleven blocks.
            yield "query", 7, 70, 2
            yield "replace", ((0, 3), (0, 3))
            yield "query", 0, 73, 3
        yield "query", 0, 73, 0
    for i in range(40):
        yield "repeat", i, 13, 0
    yield "repeat", 0, 13, 0
    yield "clear",
    yield "query", 0, 73, 0


def long_runs():
    for edits in ((), ((2, 6), (2, 5)), ((2, 1),)):
        yield "replace", edits
        for start in (4, 0, 1, 2, 3, WIDTH, 4):
            for count in (0, 1, 2, 3, 4, 19, 2**63 - 1):
                yield "repeat", 2, count, start
    yield "clear",
    yield "repeat", 2, 2**63 - 1, 4


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load("interval_base", base_path).Interval
    make = load("interval_candidate", candidate_path).make
    rng = Random(2)
    exercise(base, make, "editing", tuple(rng.randrange(1, 9) for _ in range(43)),
             5, editing())
    exercise(base, make, "windows", (1,) * 73, 7, windows())
    exercise(base, make, "long runs", (5, 7, 3), 2, long_runs(), compact=True)
    print("PASS")


if __name__ == "__main__":
    main(argv[1], argv[2])
