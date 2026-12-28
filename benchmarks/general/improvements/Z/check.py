"""Check full replies against chronological replay and audit row visits."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(job):
    kind, rows, reads = job
    initial = {"tile": bytes(64), "garage": (50, 0, 0), "menu": ()}[kind]
    states = {}
    waiting = {}
    replies = [None] * len(reads)
    for index, (cut, key) in enumerate(reads):
        waiting.setdefault(cut, []).append((index, key))
    for cut in range(len(rows) + 1):
        if cut:
            key, reset, arg = rows[cut - 1]
            before = states.get(key, initial)
            if reset:
                after = arg
            elif kind == "tile":
                offset, data = arg
                pixels = list(before)
                for j, pixel in enumerate(data, offset):
                    pixels[j] = pixel
                after = bytes(pixels)
            elif kind == "menu":
                after = ((arg,) + tuple(x for x in before if x != arg))[:6]
            else:
                cap, count, lost = before
                demand = count + arg
                after = cap, min(cap, max(0, demand)), lost + max(0, demand - cap)
            states[key] = after
        for index, key in waiting.get(cut, ()):
            replies[index] = states.get(key, initial)
    return tuple(replies)


def identical(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(identical(x, y) for x, y in zip(a, b))
    return a == b


def edges():
    choices = {
        "tile": ((1, True, b"A" * 64), (1, False, (0, b"BC")),
                 (1, False, (1, b"D")), (-1, False, (63, b"E"))),
        "garage": ((1, True, (3, 2, 1)), (1, False, 7), (1, False, -4), (-1, False, 51)),
        "menu": ((1, True, (4, 3, 2, 1, 0, -1)), (1, False, 5),
                 (1, False, 2), (-1, False, 7)),
    }
    for kind, moves in choices.items():
        yield kind + "-empty", (kind, (), ())
        yield kind + "-initial", (kind, (), ((0, -1), (0, 0), (0, -1)))
        yield kind + "-silent", (kind, moves, ())
        reads = ((4, 1), (3, -1), (0, 1), (1, 1), (4, -1), (4, 1), (2, 1), (3, 1), (2, 99))
        for j, rows in enumerate(product(moves, repeat=4)):
            yield f"{kind}-short-{j}", (kind, rows, reads)

    paint = ((2, True, bytes(range(64))), (2, False, (64, b"")),
             (2, False, (0, b"a" * 32)), (2, False, (32, b"b" * 32)),
             (2, False, (8, b"C" * 10)), (2, False, (6, b"d" * 28)),
             (2, False, (0, b"E" * 16)), (2, False, (0, b"f" * 64)))
    yield "paint-across-reads", ("tile", paint, ((6, 2), (3, 2), (8, 2), (7, 2), (2, 2), (6, 2)))
    yield "paint-overlap", ("tile", paint, ((7, 2),))
    stripes = tuple((3, False, (i, bytes([i]))) for i in range(64))
    yield "paint-sixty-four", ("tile", stripes, ((64, 3), (0, 4)))
    commands = ((3, True, tuple("abcdef")),) + tuple(
        (3, False, x) for x in "hiiihklmlhhhhhjfihjopxn")
    yield "menu-eviction", ("menu", commands, ((12, 3), (6, 3), (len(commands), 3), (1, 3)))
    yield "menu-late-ties", ("menu", commands, ((len(commands), 3),) * 20)
    dense = tuple((i % 2, False, i % 19) for i in range(128))
    yield "dense-calendar", ("menu", dense, tuple((i * 71 % 129, i % 2) for i in range(129)))
    garage = ((1, True, (0, 0, 8)),) + tuple(
        (1, False, x) for x in (0, 9, 4, -18, -9, 0, 31, 10**25, -(10**30)))
    yield "closed-garage", ("garage", garage, ((9, 1), (10, 1), (4, 1), (9, 1), (1, 1)))
    run = tuple((3, False, v) for v in (1, 4, 0) * 100 + (-4, -3) * 80 + (3,) * 256)
    yield "long-runs", ("garage", run, ((len(run), 3), (436, 3), (100, 3), (416, 3)))

    for pad in (0, 200):
        prefix = ((9, False, 1),) * pad + (
            (1, True, (4, 2, 17)), (2, True, (1, 0, 4)), (1, False, 4),
            (3, False, 12), (2, False, 5))
        p = len(prefix)
        for n in (103, 104, 105):
            rows = prefix + alternating(n) + ((4, True, (7, 0, 21)),)
            end = len(rows)
            reads = ((end, 1), (p, 1), (p - 1, 2), (pad + 1, 1), (end - 3, 1),
                     (p, 1), (end, 4), (end, 2), (pad, 1), (0, -7))
            yield f"join-{pad}-{n}", ("garage", rows, reads)
    block = ((9, False, 3),) * 125 + ((1, True, (3, 1, 7)),) + alternating(110)
    yield "disjoint-joins", ("garage", block * 3, ((472, 1), (236, 1), (708, 1)))
    for seed in (1, 2):
        rng = Random(seed)
        for case in range(10):
            rows = []
            for _ in range(420):
                key = rng.randrange(3)
                if rng.randrange(90) == 0:
                    cap = rng.randrange(16)
                    rows.append((key, True, (cap, rng.randrange(cap + 1), rng.randrange(9))))
                else:
                    rows.append((key, False, rng.randrange(-13, 14)))
            reads = tuple((rng.randrange(421), rng.randrange(3)) for _ in range(10))
            yield f"mixed-{seed}-{case}", ("garage", tuple(rows), reads + ((420, 0), (420, 1)))


def alternating(length):
    return tuple((1, False, -1 if i % 2 else 1) for i in range(length))


def examples():
    hidden = ((1, False, (4, b"x")),) * 1024
    cover = tuple((1, False, (8 * i, bytes([i + 1]) * 8)) for i in range(8))
    yield "covered", ("tile", hidden + cover, ((1032, 1),))
    rows = ((9, False, 3),) * 1024 + ((1, True, (4, 1, 0)),) + alternating(68)
    yield "near-reset", ("garage", rows, ((len(rows), 1),))
    yield "adverse", ("garage", alternating(1024), ((1024, 1),))
    yield "arrivals", ("garage", ((1, False, 2),) * 1024, ((1024, 1), (1024, 2)))
    commands = tuple((1, False, i % 6) for i in range(1024))
    yield "recent", ("menu", commands, ((1024, 1),))


def explicit_coverage(rows, reads):
    """Count positions in the union of reset-to-read intervals for small jobs."""
    last = {}
    mask = 0
    start = 0
    for cut, key in sorted(reads):
        for p in range(start, cut):
            slot, reset, _ = rows[p]
            if reset:
                last[slot] = p
        mask |= (1 << cut) - (1 << last.get(key, 0))
        start = cut
    return mask.bit_count()


def audit_visits(job, method, expected):
    kind, rows, reads = job
    visits = [0] * len(rows)

    class CountedRows(tuple):
        def __getitem__(self, i):
            visits[i] += 1
            return super().__getitem__(i)

    reply = method((kind, CountedRows(rows), reads))
    if not identical(reply, expected):
        raise AssertionError((method.__name__, "counted reply", expected, reply))
    if method is improved:
        limit = 2 if kind == "garage" else 1
        union = explicit_coverage(rows, reads)
        if max(visits, default=0) > limit or sum(visits) > limit * union:
            raise AssertionError(("too many visits", kind, max(visits), sum(visits), union))
    return sum(visits)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original module and then the rival module.")
    original = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = (original.direct, original.strong, original.optimized, rival.competitor, improved)
    saved = []
    total = 0
    failures = []

    def check(label, job, keep=False):
        nonlocal total
        total += 1
        expected = oracle(job)
        for method in methods:
            try:
                received = method(job)
                if not identical(received, expected):
                    raise AssertionError((expected, received))
                if method is improved:
                    audit_visits(job, method, expected)
                if keep:
                    saved.append((label, method.__name__, received, expected))
            except Exception as exc:
                failures.append((label, method.__name__, repr(exc)))

    for seed in (1, 2):
        for name, job in original.cases(seed).items():
            check(f"visible-{seed}-{name}", job, True)
    for name, job in edges():
        check(name, job)
    print("Row fetches", *(method.__name__ for method in methods))
    for name, job in examples():
        check(name, job)
        expected = oracle(job)
        print(name, *(audit_visits(job, method, expected) for method in methods))
    for name, method, received, expected in saved:
        if not identical(received, expected):
            failures.append((name, method, "saved reply changed"))
    print(total, "jobs,", len(saved), "retained replies,", len(failures), "failures")
    if failures:
        for failure in failures:
            print(failure)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
