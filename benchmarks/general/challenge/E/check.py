"""Usage: python3 -B check.py path/to/trial.py"""
from collections import Counter
from html import escape
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import isqrt
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def walk(data, itinerary):
    previous = None
    result = 0
    for a, b in itinerary:
        step = 1 if a <= b else -1
        for i in range(a, b + step, step):
            p = data[i]
            if previous is not None:
                result += isqrt((previous[0] - p[0]) ** 2 + (previous[1] - p[1]) ** 2)
            previous = p
    return result


def oracle(payload):
    kind, data, requests = payload
    if kind == "signal":
        return tuple(sum(w * sum(s * s for s in data[a + j * h:a + j * h + n])
                         for j, w in enumerate(taps)) for a, n, h, taps in requests)
    if kind == "book":
        lengths = tuple(len(("<p>" + escape(s) + "</p>\n").encode("ascii")) for s in data)

        def size(layout):
            return sum(sum(lengths[a:b]) for a, b in layout)
    else:
        def size(layout):
            return walk(data, layout)
    return tuple(size(new) - size(old) for old, new in requests)


def coverage(payload):
    """Independent point expansion. Excludes trail connectors."""
    kind, _, requests = payload
    union, local = set(), 0
    for request in requests:
        weights = Counter()
        if kind == "signal":
            start, width, stride, taps = request
            for w in taps:
                for i in range(start, start + width):
                    weights[i] += w
                start += stride
        else:
            for sign, path in zip((-1, 1), request):
                for a, b in path:
                    for i in range(min(a, b), max(a, b)):
                        weights[i] += sign
        for i, weight in weights.items():
            if weight:
                union.add(i)
                local += 1 if kind == "signal" else abs(weight)
    return len(union), local


def challenges(seed):
    rng = Random(seed)
    samples = tuple(rng.randrange(-120, 121) for _ in range(48))
    for taps in product((-1, 0, 2), repeat=4):
        for width, stride in ((0, 1), (3, 0), (2, 4), (12, 2), (15, 5)):
            yield "signal", samples, ((1, width, stride, taps),)

    book = ("", "'\"<&>", "one", "two\n", "&lt;", "five", "\x00") * 3
    track = tuple((rng.randrange(-8, 8), rng.randrange(-8, 8)) for _ in range(21))
    for _ in range(36):
        size = rng.randrange(1, 11)
        signals = []
        for _ in range(size):
            k = rng.randrange(7)
            stride = rng.randrange(6)
            width = rng.randrange(20)
            start = rng.randrange(len(samples) + 1 - width - max(0, k - 1) * stride)
            taps = tuple(rng.randrange(-3, 4) for _ in range(k))
            signals.append((start, width, stride, taps))
        yield "signal", samples, tuple(signals)
        for kind, data in (("book", book), ("trail", track)):
            limit = len(data) + int(kind == "book")

            def layout():
                spans = []
                for _ in range(rng.randrange(7)):
                    a, b = rng.randrange(limit), rng.randrange(limit)
                    spans.append((b, a) if kind == "book" and b < a else (a, b))
                return tuple(spans)

            yield kind, data, tuple((layout(), layout()) for _ in range(size))

    yield "book", book, (((), ((0, 2), (1, 3), (1, 3))), (((2, 4),), ()))
    yield "trail", track, ((((5, 2), (7, 7)), ((2, 5), (7, 7))),)
    yield "trail", track, ((((0, 5),), ((0, 2), (3, 5))),
                           (((5, 0),), ((5, 3), (2, 0))))
    yield "signal", samples, ((0, 2, 1, (1,)), (0, 2, 1, (-1,)))
    # Support can extend beyond a window. Even the gap between nonzero
    # taps can exceed the width when one difference spans several zeros.
    yield "signal", samples, ((0, 12, 1, (1, -1) * 12),)
    yield "signal", samples, ((0, 8, 1, (1, -1, 1) + (0,) * 9 + (-1, 1, -1)),)
    # A full index can replace partial work in the middle of an answer.
    yield "book", book, (((), ((0, 7),) * 4), (((3, 8),), ()))
    yield "trail", track, (((), ((0, 19), (18, 2))), (((8, 0),), ((6, 3),)))
    yield "signal", samples, ((0, 0, 1, (2, 1)), (0, 48, 0, (2, 1)), (0, 48, 0, (1,)))
    for kind in ("book", "signal", "trail"):
        yield kind, (), ()
    yield "book", (), (((), ()),)
    yield "trail", (), (((), ()),)
    yield "signal", (), ((0, 0, 0, ()), (0, 0, 0, (-1, 2)))


def main(path):
    if not __debug__:
        raise RuntimeError("Run without -O")
    target = load("reference", path)
    rival = load("candidate", Path(__file__).with_name("competitor.py"))
    methods = (rival.competitor, target.direct, target.strong, target.optimized)

    def compare(payload):
        expected = oracle(payload)
        saved = [fn(payload) for fn in methods]
        for fn, result in zip(methods, saved):
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == expected, (fn.__name__, payload[0], result, expected)
        return saved[0]

    print("seed case global_support per_answer_units")
    extras = 0
    for seed in (1, 2):
        cases = target.cases(seed)
        saved = []
        for name, payload in cases.items():
            saved.append(compare(payload))
            print(seed, name, *coverage(payload))
        for payload in challenges(seed):
            compare(payload)
            extras += 1
        for payload, old in zip(cases.values(), saved):
            assert old == rival.competitor(payload) == oracle(payload)
    repeats = ("signal", tuple(range(64)), tuple((3, 40, 1, (-j, j)) for j in range(1, 21)))
    assert coverage(repeats) == (2, 40)
    compare(repeats)
    print("Passed", extras + 1, "additional payloads")


if __name__ == "__main__":
    main(sys.argv[1])
