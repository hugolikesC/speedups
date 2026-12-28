"""Replay pen movements through two interval engines and a geometric oracle."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def blocked(self, *args):
        raise TypeError("opaque record or contribution")

    __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = blocked
    __bool__ = __iter__ = __repr__ = __setattr__ = __delattr__ = blocked


def join(left, right):
    a, b = left.data, right.data
    if not a:
        return right
    if not b:
        return left
    # Count, displacement, then min and max on both axes with source positions.
    edges = []
    for i, delta in ((3, a[1]), (4, a[1]), (5, a[2]), (6, a[2])):
        x, pos = b[i]
        x += delta
        better = x < a[i][0] if i % 2 else x > a[i][0]
        edges.append((x, pos) if better else a[i])
    return Opaque((a[0] + b[0], a[1] + b[1], a[2] + b[2], *edges))


def scanner(states):
    def scan(piece, offset, heading):
        if type(piece) is not tuple or not piece:
            raise AssertionError("expected a nonempty tuple")
        result = Opaque(())
        for pos, move in enumerate(piece, offset):
            u, v, turn = move.data
            x, y = ((u, v), (-v, u+v), (-u-v, u), (-u, -v),
                    (v, -u-v), (u+v, -u))[heading]
            result = join(result, Opaque((1, x, y, (x, pos), (x, pos), (y, pos), (y, pos))))
            heading = (heading + turn) % states
        return heading, result
    return scan


def oracle(rows, states, op, start, end, heading):
    """Walk endpoint coordinates directly without invoking scan or join."""
    if op == "query":
        count = end - start
        moves = ((i, 1) for i in range(start, end))
    else:
        count = end
        if count > 6 and rows[start][2] % states:
            # A six-turn orbit returns to its origin and repeats its endpoints.
            moves = [(start, 1)] * (6 + count % 6)
        elif count > 6:
            # Straight line. Its endpoints bound all intermediate positions.
            moves = [(start, 1), (start, count - 1)]
        else:
            moves = [(start, 1)] * count
    if not count:
        return heading, ()
    x = y = 0
    points = []
    for pos, scale in moves:
        u, v, turn = rows[pos]
        for _ in range(heading):
            u, v = -v, u + v
        x += scale * u
        y += scale * v
        points.append((x, y, pos))
        heading = (heading + scale * turn) % states
    edges = []
    for axis in (0, 1):
        for select in (min, max):
            p = select(points, key=lambda point: point[axis])
            edges.append((p[axis], p[2]))
    return heading, (count, x, y, *edges)


def exact(got, expected):
    if type(got) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(got) == len(expected) and all(exact(a, b) for a, b in zip(got, expected))
    return got == expected


def check_reply(reply, expected, unit, where):
    if expected is None:
        if reply is not None:
            raise AssertionError((where, "mutator returned a value"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError((where, "wrong result type"))
    observed = reply[0], reply[1].data
    if not exact(observed, expected):
        raise AssertionError((where, "expected", expected, "received", observed))
    if not expected[1] and reply[1] is not unit:
        raise AssertionError((where, "empty operation lost the supplied identity"))


def replay(base, make, scenario, rows, width, states, operations):
    unit = Opaque(())
    initial = tuple(Opaque(r) for r in rows)
    args = initial, scanner(states), join, unit
    kwargs = dict(width=width, states=states)
    engines = (("original", base(*args, **kwargs)), ("candidate", make(base, *args, **kwargs)))
    data = list(rows)
    saved, counts = [], Counter()
    for step, (op, *params) in enumerate(operations, 1):
        counts[op] += 1
        if op == "replace":
            call = (tuple((i, Opaque(r)) for i, r in params[0]),)
            for i, r in params[0]:
                data[i] = r
            expected = None
        elif op == "clear":
            call, expected = (), None
        else:
            expected = oracle(data, states, op, *params)
            call = params if params[2] else params[:2]
        for name, engine in engines:
            where = scenario, step, name, op, params
            try:
                reply = getattr(engine, op)(*call)
            except Exception as error:
                raise AssertionError((where, type(error).__name__)) from error
            check_reply(reply, expected, unit, where)
            if expected is not None:
                saved.append((reply, expected, unit, where))
    print(scenario, dict(counts), "per engine")
    return saved


def preview():
    # Inspect overlapping strokes while rotating a pen on a triangular grid.
    yield "query", 0, 29, 0
    for i in range(24):
        start = (i * 5) % 19
        yield "query", start, start + 9, i % 6
        yield "repeat", start, 3 + i, i % 6
        if i % 4 == 0:
            yield "replace", ((start, (i - 5, 3, 2)),)
            yield "repeat", start, 3 + i, i % 6
        if i == 11:
            yield "clear",
        yield "query", 0, 29, i % 6
    yield "replace", ((8, (3, -1, 2)), (9, (-1, 3, 0)))
    for count in (0, 1, 15, 16, 17, 255, 256, 257, 4095, 4097, (1 << 63) - 1):
        yield "repeat", 8, count, 5
        yield "repeat", 9, count, 2
    yield "query", 29, 29, 3


def boundaries():
    # Twelve pages, three items in the last. Fill more than one cache of cuts.
    full = ("query", 0, 47, 0)
    yield full
    for length in range(12, 47):
        for lo in range(48 - length):
            yield "query", lo, lo + length, 0
    for pos in (46, 44, 0, 21):
        yield "repeat", pos, 291, 0
        yield "replace", ((pos, (1, 1, 0)), (pos, (-4, 0, 0)))
        yield "query", 1, 46, 0
        yield full
        yield "repeat", pos, 291, 0
    # Updates accumulate across calls. The partial reads must leave the
    # outstanding repairs intact even as they fill fresh boundary summaries.
    for dirty in ((0, 1, 4, 7, 11), (0, 2, 4, 6, 8, 10), (11,), (1, 8)):
        for j in dirty:
            yield "replace", ((4*j, (j, -j, 0)),)
        for lo in (1, 2, 3, 5, 6, 1):
            yield "query", lo, 45, 0
        yield full
        yield full
    yield "replace", ()
    yield "clear",
    yield full


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("original_interval", original).Interval
    make = load("candidate_interval", candidate).make
    strokes = tuple(((i*3) % 7 - 3, i % 5 - 2, i % 6) for i in range(47))
    saved = replay(base, make, "preview", strokes[:29], 3, 6, preview())
    saved.extend(replay(base, make, "boundaries", strokes, 4, 1, boundaries()))
    saved.extend(replay(base, make, "empty", (), 4, 1,
                        (("query", 0, 0, 0), ("replace", ()), ("clear",))))
    for record in saved:
        check_reply(*record)
    print(len(saved), "saved replies checked after release")


if __name__ == "__main__":
    main(*sys.argv[1:])
