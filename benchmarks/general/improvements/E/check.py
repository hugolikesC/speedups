"""Check the five implementations against literal output construction."""

import importlib.util
import sys
from copy import deepcopy
from hashlib import sha256
from html import escape
from itertools import permutations, product
from math import isqrt
from pathlib import Path

from improved import _groups, improved


# The two source files were inspected before import. Reject a different version.
_TRIAL = "a1f3e9b852d6d1ae1528045e8896462514810a88780fa628db51822e4b99889a"
_RIVAL = "b06568dc000cdf5a2c8e8a375389587455690d4c0717aa875e133685c40043cf"


def load(name, filename, expected):
    path = Path(filename)
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Inspect the changed " + name + " source before updating its digest")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(payload):
    kind, data, requests = payload

    def export(layout):
        return sum(len("<p>" + escape(data[i]) + "</p>\n")
                   for a, b in layout for i in range(a, b))

    def walk(path):
        visits = []
        for a, b in path:
            step = 1 if a <= b else -1
            visits.extend(range(a, b + step, step))
        return sum(isqrt(sum((u - v) ** 2 for u, v in zip(data[i], data[j])))
                   for i, j in zip(visits, visits[1:]))

    if kind == "signal":
        return tuple(sum(w * data[a + j * step + k] ** 2
                         for j, w in enumerate(taps) for k in range(width))
                     for a, width, step, taps in requests)
    measure = export if kind == "book" else walk
    return tuple(measure(new) - measure(old) for old, new in requests)


def same(label, actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((label, type(actual), len(expected)))
    for i, (a, e) in enumerate(zip(actual, expected)):
        if type(a) is not int or a != e:
            raise AssertionError((label, i, type(a), a, e))


def count_work(run, payload, expected):
    """Count sample products, catalog entries fetched or x differences."""
    kind, data, requests = payload
    count = 0

    class Sample(int):
        def __mul__(self, factor):
            nonlocal count
            count += 1
            return int(self) * int(factor)

    class Catalog:
        def __len__(self):
            return len(data)

        def __getitem__(self, key):
            nonlocal count
            out = data[key]
            count += len(out) if isinstance(key, slice) else 1
            return out

    class Coordinate(int):
        def __sub__(self, other):
            nonlocal count
            count += 1
            return int(self) - int(other)

    if kind == "signal":
        source = tuple(map(Sample, data))
    elif kind == "book":
        source = Catalog()
    else:
        source = tuple((Coordinate(x), y) for x, y in data)
    same(run.__name__, run((kind, source, requests)), expected)
    return count


def boundaries():
    for kind in ("signal", "book", "trail"):
        yield "empty " + kind, (kind, (), ())
    yield "no windows", ("signal", (), ((0, 0, 0, (9, -1)), (0, 0, 7, ())))
    yield "empty book", ("book", (), (((), ((0, 0),)),))
    yield "empty trail", ("trail", (), (((), ()),))
    filters = tuple((1, width, stride, taps)
                    for width in range(5) for stride in range(4)
                    for n in range(4) for taps in product((-1, 0, 1), repeat=n))
    yield "tiny filters", ("signal", tuple(range(-5, 6)), filters)

    for kind, data, ranges in (
        ("book", ("", "<'&\">"), ((0, 0), (0, 2), (1, 2), (2, 2))),
        ("trail", ((0, 0), (-3, 4)), tuple(product(range(2), repeat=2))),
    ):
        layouts = ((),) + tuple((r,) for r in ranges) + tuple(product(ranges, repeat=2))
        yield "tiny " + kind, (kind, data, tuple(product(layouts, repeat=2)))

    big = 2**110 + 5
    samples = tuple(big - i * i for i in range(401))
    yield "colliding endpoints", ("signal", samples, (
        (0, 50, 25, (2, -2, 2, -2, 2, -2, 2, -2)),
        (0, 60, 25, (9, -9, 2, -4, 0, 0, 6, 0, -2)),
        (1, 80, 40, (0, -big, big, 0)),
        (20, 170, 40, (1, 0, 0, -1)),
        (0, 100, 40, (1, 0, -1)),
        (0, 400, 1, (1, -1)),
        (0, 401, 0, (big, big, -2 * big)),
        (1, 400, 0, (big, big, -1)),
        (1, 32, 33, (-7, 0, 4)),
        (0, 33, 33, (2, -1, 2)),
        (401, 0, 0, (0, 2)),
    ))
    yield "gap in dense table", ("signal", samples[:64], (
        (0, 16, 0, (4,)), (47, 17, 0, (8,)), (47, 17, 0, (7,)),
        (0, 16, 0, (6,)), (64, 0, 1, ()), (64, 0, 0, (-1,))))
    yield "oversized paragraph", ("book", ["&" * 2049, "a" * 2048, "", "x"] * 5, [
        [[], [[0, 1], [0, 1], [0, 1]]],
        [[[0, 6]], [[0, 1], [1, 2], [2, 6]]],
        [[[0, 12], [3, 14]], [[1, 7], [1, 7], [5, 5]]],
        [[[0, 20]], [[0, 20], [11, 18]]],
    ])
    points = tuple((big * i, i % 5) for i in range(20))
    yield "oriented connectors", ("trail", points, (
        (((0, 19),), ((0, 3), (4, 6), (6, 19))),
        (((19, 0),), ((19, 10), (9, 9), (8, 0))),
        (((1, 8), (1, 8)), ((1, 8), (8, 1))),
        (((1, 1), (11, 11)), ((11, 1),)),
        (((4, 5), (0, 5), (11, 12)), ((19, 0), (0, 19))),
        ((), ((1, 7), (7, 15), (16, 19))),
    ))


def stress():
    samples = tuple(i % 41 - 18 for i in range(4096))
    m = 64
    offsets = tuple(13 * i % m for i in range(m))
    shifted = tuple((((i, i + 2 * m),), ((i + m, i + 3 * m),)) for i in offsets)
    yield "shared strip signal", ("signal", samples, tuple(
        (i, 2 * m, m, (-1, 1)) for i in offsets))
    yield "shared strip book", ("book", tuple(str(v) for v in samples), shifted)
    yield "shared strip trail", ("trail", tuple(
        (i * 3, i % 13) for i in range(m * m + 1)), shifted)

    yield "moving filters", ("signal", samples, tuple(
        (i % 2, 1024, 64, (i + 1, -i - 1)) for i in range(40)))
    text = tuple("frame <" + str(i) + "> & 'x'" for i in range(1024))
    points = tuple((i * 3, i % 11) for i in range(1025))
    moves = tuple((((150 + i % 4, 550 + i % 4),), ((172 + i % 4, 581 + i % 4),))
                  for i in range(30))
    yield "moving book", ("book", text, moves)
    yield "moving trail", ("trail", points, tuple(
        (old, ((b, a),)) for old, ((a, b),) in moves))
    yield "repeated thin bands", ("signal", samples, tuple(
        (5, 400, 1, (i, -i)) for i in range(1, 41)))
    yield "frequent long overlap", ("book", text, (
        ((), ((0, 900),) * 3 + ((5, 899),) * 4),
        (((110, 900),), ((100, 110), (111, 901))),
        (((0, 40),), ((40, 80), (81, 101))),
    ))
    yield "repeated chapters", ("book", text, (
        (((35, 39),) * 80, ((36, 39),) * 80 + ((36, 37),) * 4),
        (((7, 52),) * 33, ((7, 32), (32, 52)) * 33),
    ))
    yield "repeated laps", ("trail", points, (
        ((), ((33, 35), (35, 33)) * 70),
        (((20, 23), (23, 20)) * 35, ((20, 22), (23, 22), (22, 20)) * 35),
    ))

    # Dense sets of distinct cuts, holes, touching tiles and bridges over
    # already closed runs. Change the insertion order without changing support.
    bridges = ((0, 768, 0, (1,)), (256, 768, 0, (4,)), (1024, 256, 0, (-4,)),
               (2048, 896, 0, (2,)), (2450, 830, 0, (-5,)))
    bands = tuple((tile * 256 + j, 64, 0, (j + 1,))
                  for tile in (0, 1, 3, 4, 6, 9, 10, 11, 12, 15)
                  for j in range(0, 32, 4))
    windows = bridges + bands
    for i, order in enumerate((windows, windows[::-1], windows[1::2] + windows[::2])):
        yield "tile merge " + str(i), ("signal", samples, order)


def check_groups():
    # Make every start order possible for two bridges, a seam, a gap and
    # an island. Enough unique boundaries force the tiled path.
    runs = ((0, 512), (256, 1024), (768, 1350), (1280, 1536), (2048, 2144))
    checked = 0
    for order in permutations(runs):
        index, intervals = {}, []
        for start, end in order:
            for j in range(16):
                a, b = start + j, end - j
                intervals.append((a, b))
                index[a] = max(index.get(a, a), b)
                index.setdefault(b, b)
        groups = list(_groups(index, len(intervals), 768))
        owner = {x: i for i, cuts in enumerate(groups) for x in cuts}
        if (len(groups) < 2 or any(cuts != sorted(cuts) for cuts in groups)
                or sum(map(len, groups)) != len(index) or owner.keys() != index.keys()
                or any(owner[a] != owner[b] for a, b in intervals)):
            raise AssertionError(("component partition", order))
        checked += 1
    print("Checked", checked, "tile insertion orders")


def main(original, rival):
    trial = load("trial", original, _TRIAL)
    challenge = load("challenge", rival, _RIVAL)
    methods = trial.direct, trial.strong, trial.optimized, challenge.competitor, improved
    saved = []
    batches = replies = 0

    def verify(label, payload, show):
        nonlocal batches, replies
        snapshot = deepcopy(payload)
        expected = literal(payload)
        counts = []
        for method in methods:
            result = method(payload)
            same((label, method.__name__), result, expected)
            saved.append((label, result, expected))
            if show:
                counts.append(count_work(method, payload, expected))
            if snapshot != payload:
                raise AssertionError((label, method.__name__, "mutated input"))
        if show:
            print(label, *counts, sep="  ")
        batches += 1
        replies += len(expected)

    print("Case", *(f.__name__ for f in methods), sep="  ")
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            verify(f"{name} {seed}", payload, True)
    for name, payload in boundaries():
        verify(name, payload, name == "gap in dense table")
    for name, payload in stress():
        verify(name, payload, True)
    for name, result, expected in saved:
        same(name, result, expected)
    print("Verified", batches, "batches and", replies, "ordered answers per method")
    check_groups()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original module and the challenge module")
    main(*sys.argv[1:])
