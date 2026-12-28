"""Replay with python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque value")

    __setattr__ = __eq__ = __ne__ = __iter__ = __bool__ = __repr__ = forbidden


def exact(got, expected):
    if type(got) is not type(expected):
        return False
    if type(expected) is Opaque:
        return exact(got.payload, expected.payload)
    if type(expected) is tuple:
        return len(got) == len(expected) and all(exact(a, b) for a, b in zip(got, expected))
    return got == expected


def callbacks(height, totals):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trail = []
        pages = 0
        for i, ticket in enumerate(piece, offset):
            rows, flag = ticket.payload
            count, end = divmod(state + rows, height)
            if rows and not totals:
                trail.append((i, rows, flag, state, count))
            state = end
            pages += count
        return state, pages if totals else (Opaque(tuple(trail)) if trail else None)

    def join(left, right):
        if totals:
            return left + right
        if left is None:
            return right
        if right is None:
            return left
        return Opaque(left.payload + right.payload)

    return scan, join, 0 if totals else None


def oracle(queue, height, totals, method, args):
    if method == "replace":
        for i, ticket in args[0]:
            queue[i] = ticket.payload
        return None
    if method == "clear":
        return None
    a, b, start = args
    if totals:
        used = b * queue[a][0] if method == "repeat" else sum(x for x, _ in queue[a:b])
        return (start + used) % height, (start + used) // height
    # Absolute accumulated rows give the starting slot and page delta of
    # each printed ticket without evaluating the scanner or its join.
    used = start
    trail = []
    for j in range(b if method == "repeat" else b - a):
        i = a if method == "repeat" else a + j
        rows, flag = queue[i]
        if rows:
            end = used + rows
            trail.append((i, rows, flag, used % height, end // height - used // height))
            used = end
    return used % height, Opaque(tuple(trail)) if trail else None


def replay(base, make, name, items, commands, height, width, totals=False):
    queue = [ticket.payload for ticket in items]
    args = (items,) + callbacks(height, totals)
    engines = (base(*args, width=width, states=height),
               make(base, *args, width=width, states=height))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for step, (method, *args) in enumerate(commands, 1):
        counts[method] += 1
        wanted = oracle(queue, height, totals, method, args)
        for who, obj in zip(("reference", "candidate"), engines):
            answer = getattr(obj, method)(*args)
            if not exact(answer, wanted):
                raise AssertionError((name, who, step, method, "immediate mismatch"))
            if wanted is not None:
                saved.append((step, who, answer, wanted))
    del obj, engines
    for step, who, answer, wanted in saved:
        if not exact(answer, wanted):
            raise AssertionError((name, who, step, "retained reply changed"))
    print(name, counts, "ordered operations", sum(counts.values()))


def ordinary(rng, n):
    for turn in range(24):
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        i = rng.randrange(n)
        state = rng.randrange(12)
        yield "query", a, b, state
        yield "repeat", i, rng.randrange(18), state
        yield "replace", ((i, Opaque((1, True))), (i, Opaque((1, 1))))
        yield "repeat", i, 9, state
        yield "query", 0, n, state
        yield "replace", ((i, Opaque((1, True))),)
        yield "query", 0, n, state
        if turn % 7 == 0:
            yield "clear",


def boundaries(items):
    n = len(items)
    # Even starts and odd ends force 544 distinct endpoint keys.
    for i in range(0, 544, 2):
        yield "query", i, i + 41, 0
    # Reuse endpoints across different pivots, directions and alignments.
    pairs = ((0, 41), (0, 63), (63, 97), (3, 63), (3, 67), (1, 68),
             (8, 64), (0, 64), (64, 128), (3, 68), (0, n), (1, n), (n, n))
    for lo, hi in pairs:
        yield "query", lo, hi, 0
    yield "replace", ((4, items[4]),)
    yield "replace", ()
    for pos in (63, 64, n - 1):
        yield "repeat", pos, 17, 0
        yield "replace", ((pos, Opaque((4, True))), (pos, Opaque((0, 0))))
        yield "repeat", pos, 17, 0
        yield "query", 0, n, 0
        for lo, hi in reversed(pairs):
            yield "query", lo, hi, 0
    yield "replace", tuple((i, Opaque((0, False))) for i in range(0, n, 8))
    yield "query", 0, n, 0
    yield "clear",
    for lo, hi in pairs:
        yield "query", lo, hi, 0


def large():
    for ticket in (Opaque((4, 1)), Opaque((0, False)), Opaque((7, 0))):
        yield "replace", ((1, ticket),)
        for count in (0, 1, 2**20 + 1, 2**62, 2**63 - 1):
            for state in (0, 3, 10):
                yield "repeat", 1, count, state
        yield "query", 0, 3, 10
    yield "clear",
    yield "repeat", 1, 2**63 - 1, 10


def main(path, candidate_path):
    base = load("base_interval", path).Interval
    make = load("checked_candidate", candidate_path).make
    for seed in (1, 2):
        rng = Random(seed)
        items = tuple(Opaque((rng.randrange(19), bool(i % 2))) for i in range(73))
        replay(base, make, f"print queue {seed}", items, ordinary(rng, len(items)), 12, 5)
    items = tuple(Opaque((i % 8 + 1, i % 2)) for i in range(587))
    replay(base, make, "moving boundaries", items, boundaries(items), 1, 17)
    replay(base, make, "large copies", items[:3], large(), 11, 1, totals=True)
    empty = (("query", 0, 0, 2), ("replace", ()), ("clear",), ("query", 0, 0, 0))
    replay(base, make, "empty queue", (), empty, 3, 1)
    print("PASS")


if __name__ == "__main__":
    main(argv[1], argv[2])
