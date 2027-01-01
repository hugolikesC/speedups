"""Differential checks and callback counts. Pass the trusted interval.py path."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
from sys import argv


def load(path):
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def forbidden(*args):
    raise AssertionError("attempted to inspect an opaque value")


class Box(tuple):
    __slots__ = ()
    __hash__ = None
    __bool__ = __len__ = __iter__ = __getitem__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __repr__ = __str__ = forbidden


def unbox(value):
    assert type(value) is Box
    return tuple.__getitem__(value, 0)


def decode(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    transform = unbox(pair[1])
    assert type(transform) is tuple and all(type(i) is int for i in transform)
    return pair[0], transform


def differential(base, make, n, width, states, rng):
    # Compose affine maps of the integers in traversal order.
    identity = Box(((1, 0, 0),))
    items = tuple(Box((rng.randrange(-10, 11),)) for _ in range(n))
    data = list(items)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and type(offset) is int
        sign, bias = 1, 0
        for i, item in enumerate(piece, offset):
            x = unbox(item) + i
            if (x + state) % 3:
                sign, bias = -sign, -bias
            bias += 7 * state - x
            state = (3 * state + x + 1) % states
        return state, Box(((sign, bias, len(piece)),))

    def join(left, right):
        a, b, c = unbox(left)
        d, e, f = unbox(right)
        return Box(((d * a, d * b + e, c + f),))

    args = items, scan, join, identity
    opts = dict(width=width, states=states)
    engine = make(base, *args, **opts)
    other = make(base, *args, **opts)
    original = base(*args, **opts)
    saved = []

    def ask(method, *args):
        got = getattr(engine, method)(*args)
        expected = getattr(original, method)(*args)
        if method == "replace":
            assert got is expected is None
            for pos, value in args[0]:
                data[pos] = value
            return
        if method == "clear":
            assert got is expected is None
            return
        assert decode(got) == decode(expected)
        saved.append((got, decode(expected)))
        i, size, state = args
        if method == "query":
            direct = scan(tuple(data[i:size]), i, state) if size > i else (state, identity)
            assert decode(got) == decode(direct)
        elif size <= 30:
            part = identity
            for _ in range(size):
                state, value = scan((data[i],), i, state)
                part = join(part, value)
            assert decode(got) == (state, unbox(part))

    ask("replace", ())
    for state in range(states):
        ask("query", 0, n, state)
        ask("query", n, n, state)
        if n:
            for count in (0, 1, 3, 7, 8, states, 29, (1 << 63) - 1):
                ask("repeat", n - 1, count, state)
    for _ in range(250):
        op = rng.randrange(20)
        state = rng.randrange(states)
        if op < 10 or not n:
            lo = rng.randrange(n + 1) if op else 0
            hi = rng.randrange(lo, n + 1) if op else n
            ask("query", lo, hi, state)
        elif op < 14:
            count = rng.choice((rng.randrange(30), (1 << rng.randrange(63)) + 3))
            ask("repeat", rng.randrange(n), count, state)
        elif op == 14:
            ask("clear")
        else:
            pos = rng.randrange(n)
            edits = [(pos, data[pos]), (pos, Box((5,)))]
            if op == 15:
                edits.extend((i, Box((i,))) for i in range(0, n, width))
            edits.append((pos, Box((rng.randrange(8),))))
            ask("replace", tuple(edits))
    ask("clear")
    assert all(decode(got) == old for got, old in saved)
    expected = scan(items, 0, 0) if n else (0, identity)
    assert decode(other.query(0, n)) == decode(expected)


def small_graphs(base, make):
    # All three-state transitions. Retain ordered words to expose rotations.
    def scan(piece, offset, state):
        assert offset == 0 and len(piece) == 1
        return piece[0][state], (state,)

    view = make(base, ((0, 1, 2),), scan, tuple.__add__, (), states=3)
    for edges in product(range(3), repeat=3):
        view.replace(((0, edges),))
        for start in range(3):
            q, word = start, ()
            for count in range(37):
                assert view.repeat(0, count, start) == (q, word)
                word += (q,)
                q = edges[q]


def counts(base, make, profile):
    states = 17 if profile == "cycle" else 1
    n = 1 if profile == "cycle" else 4096
    work = [0, 0, 0]

    def scan(piece, offset, state):
        work[0] += 1
        work[1] += len(piece)
        if profile == "selection":
            value = min(piece)
            return state, (value, offset + piece.index(value))
        total = 0
        for i, x in enumerate(piece, offset):
            total += state + i + x
            state = (state + x) % states
        return state, total

    def join(left, right):
        work[2] += 1
        if profile == "selection":
            return left if left <= right else right
        return left + right

    if profile == "selection":
        args = tuple(range(n)), scan, join, (n * 4, n)
    else:
        args = (1,) * n, scan, join, 0
    opts = dict(width=16, states=states)
    view = base(*args, **opts) if make is None else make(base, *args, **opts)
    if profile == "cycle":
        replies = [view.repeat(0, (1 << 60) + 3, q) for q in range(states)]
    elif profile == "edits":
        replies = [view.query(0, n)]
        for pos in (20, 21, 2050, 2051):
            view.replace(((pos, 2),))
            replies.append(view.query(0, n))
    elif profile == "selection":
        replies = [view.query(0, n)]
        for step in range(32):
            view.replace(((n - 1 - step % 4, n + step),))
            replies.append(view.query(0, n))
    elif profile == "bursts":
        replies = [view.query(0, n)]
        for start in (0, n - 512):
            view.replace(tuple((p, 2) for p in range(start, start + 512, 16)))
            replies.append(view.query(0, n))
            for offset in (21, 23):
                view.replace(((start + offset, 3),))
                replies.append(view.query(0, n))
    elif profile == "crossing":
        replies = [view.query(a * 16, b * 16)
                   for a in (3, 7, 13, 21, 27, 41, 49, 57)
                   for b in (130, 133, 139, 171, 187, 201, 222, 251)]
    elif profile == "fringe":
        replies = [view.query(p + 1, p + 127) for p in range(0, 2048, 256)]
    else:
        replies = [view.query(p + 1, p + 193) for p in range(0, 2048, 256)]
    return replies, tuple(work)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    base = load(Path(argv[1])).Interval
    make = load(Path(__file__).with_name("candidate.py")).make
    small_graphs(base, make)
    for seed in (1, 2):
        rng = Random(seed)
        for args in ((0, 1, 2), (1, 128, 1), (12, 1, 7), (57, 3, 1),
                     (73, 4, 6), (191, 7, 11), (257, 3, 1), (129, 1, 3)):
            differential(base, make, *args, rng)
    empty = make(base, (None,) * 20, lambda p, i, q: (q, None),
                 lambda a, b: None, None, width=1)
    assert empty.query(1, 19) == empty.repeat(3, 10**12) == (0, None)
    print("Profile, original and candidate (scan calls, scanned items, joins)")
    for profile in ("edits", "bursts", "selection", "crossing", "cycle", "fringe", "cold"):
        expected, before = counts(base, None, profile)
        actual, after = counts(base, make, profile)
        assert actual == expected
        print(profile, before, after)
    print("All checks passed")


if __name__ == "__main__":
    main()
