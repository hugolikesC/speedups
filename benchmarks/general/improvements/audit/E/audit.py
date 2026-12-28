"""Independent checks of complete ordered signed-range replies."""

from html import escape
import importlib.util
from itertools import product
from math import isqrt
import sys


def _load(name, path):
    # Supply only the two inspected sources. Import executes their top level.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _render(text):
    paragraph = "<p>" + escape(text, quote=True) + "</p>\n"
    return len(paragraph.encode("ascii"))


def _trip(points, path):
    itinerary = []
    for a, b in path:
        step = 1 if b >= a else -1
        itinerary.extend(points[i] for i in range(a, b + step, step))
    return sum(isqrt((x - u) ** 2 + (y - v) ** 2)
               for (x, y), (u, v) in zip(itinerary, itinerary[1:]))


def _reference(payload):
    kind, data, requests = payload
    if kind == "signal":
        return tuple(sum(w * data[a + j * step + i] ** 2
                         for j, w in enumerate(taps) if w for i in range(width))
                     for a, width, step, taps in requests)
    if kind == "book":
        sizes = tuple(map(_render, data))

        def size(layout):
            return sum(sizes[i] for a, b in layout for i in range(a, b))

        return tuple(size(new) - size(old) for old, new in requests)
    if kind == "trail":
        return tuple(_trip(data, new) - _trip(data, old) for old, new in requests)
    raise ValueError(kind)


def _same(tag, result, expected):
    if type(result) is not tuple or len(result) != len(expected):
        raise AssertionError((tag, "unexpected return type or length", type(result)))
    for q, (got, want) in enumerate(zip(result, expected)):
        if type(got) is not int or got != want:
            raise AssertionError((tag, "query", q, type(got), got, want))


def _layouts(ranges):
    return tuple(layout for n in range(3) for layout in product(ranges, repeat=n))


def _small():
    for kind in ("signal", "book", "trail"):
        yield "no " + kind, (kind, (), ())
    yield "empty source", ("signal", (), ((0, 0, 0, (1, -1)), (0, 0, 0, ())))

    samples = (-3, 4, 0, -2, 5)
    filters = []
    for n in range(5):
        for taps in product((-1, 0, 1), repeat=n):
            for a in range(6):
                for width in range(6 - a):
                    for step in range(6):
                        if a + width + max(0, n - 1) * step <= 5:
                            filters.append((a, width, step, taps))
    yield "short progressions", ("signal", samples, tuple(filters))

    rows = ("", "O'Brien & \"<rack>\"\n")
    ranges = tuple((a, b) for a in range(3) for b in range(a, 3))
    layouts = _layouts(ranges)
    yield "all short layouts", ("book", rows, tuple(product(layouts, repeat=2)))

    points = ((-3, 5), (2, 7), (1, -1))
    paths = _layouts(tuple(product(range(3), repeat=2)))
    yield "all short paths", ("trail", points, tuple(product(paths, repeat=2)))


def _limits():
    # A common intersection, heavy overlap and a single very large sample.
    signal = (1 << 4096,) + tuple(i % 7 - 3 for i in range(511))
    dense = tuple((a, 32, 1, (1,)) for a in range(0, 481, 16))
    yield "large prefix", ("signal", signal, dense)
    yield "strip boundaries", ("signal", signal, tuple(
        (0, 2 * step, step, (1 << 137, 0, -(1 << 137)))
        for step in (31, 32, 33)) + (
            (5, 45, 0, (1, -2, 1)), (2, 81, 0, (7, -2)),
            (0, 41, 1, (1, -1) * 24), (4, 80, 16, (2, 1, -3, 4, 5, -9))))

    paragraphs = tuple("&" * n for n in (2047, 2048, 2049)) + ("<>",) * 7
    yield "text limits", ("book", paragraphs, (
        ((), ((0, 6),)), ((), ((0, 7),)), (((1, 3),) * 32, ((1, 3),) * 32),
        (((1, 3),) * 32, ((1, 3),) * 33), (((0, 9),), ((3, 3), (1, 10)))))

    points = tuple((i * (1 << 100) + i % 3, i * i) for i in range(20))
    loop = ((0, 0), (16, 11), (10, 17), (17, 10), (8, 2))
    reverse = tuple((b, a) for a, b in reversed(loop))
    yield "turns and connectors", ("trail", points, (
        (loop, reverse), (loop * 20, reverse * 20),
        (((2, 8), (9, 16)), ((16, 2),)),
        (loop * 18, loop * 19), ((), ((0, 0), (19, 19)))))


def _tile_job():
    # Deferred spans cross exact tile boundaries inside two disconnected runs.
    spans = []
    for first in (0, 17):
        for tile in range(first, first + 12):
            for offset in (5, 50, 101):
                a = 256 * tile + offset
                spans.append((a, a + 38))
            if tile < first + 11:
                spans.append((256 * tile + 145, 256 * (tile + 2)))
    data = tuple((i * 31) % 97 - 48 for i in range(30 * 256))
    requests = tuple((a, b - a, 0, ((-1) ** j * (j + 1),))
                     for j, (a, b) in enumerate(spans))
    cuts = len({p for span in spans for p in span})
    assert cuts > 128 and cuts * cuts.bit_length() > len(spans) + max(b - a for a, b in spans)
    assert max(b for a, b in spans) - min(a for a, b in spans) > 32 * len(requests)
    return data, requests


def _packets(split):
    # A print job repeats a six-paragraph instruction card and adds a job slip.
    common = tuple(" ".join(
        f'Bin {j} uses {p + 1} <clips> & {j + p} "washers" on the frame.'
        for j in range(25 + p)) for p in range(6))
    slips = tuple(f"Bundle {i + 1} & tray <{i % 3}>." for i in range(8))
    data = common + slips
    assert max(map(len, data)) <= 2048
    jobs = []
    for i in range(8):
        small = ((0, 6),) * (i // 2)
        large = ((0, 6),) * (63 - i // 2) + ((6 + i, 7 + i),)
        if split:
            large = ((0, 3), (3, 6)) + large[1:]
        jobs.append((large, small) if i % 2 else (small, large))
    return "book", data, tuple(jobs)


def _memoized_cards(data, requests):
    """Bounded short blocks only. Count copies before escaping a paragraph."""
    cache = {}
    results = []
    for old, new in requests:
        copies = {}
        for layout, sign in ((old, -1), (new, 1)):
            for block in layout:
                copies[block] = copies.get(block, 0) + sign
        total = 0
        for (a, b), count in copies.items():
            if count:
                assert b - a <= 6
                for i in range(a, b):
                    if i not in cache:
                        cache[i] = _render(data[i])
                    total += count * cache[i]
        results.append(total)
    return tuple(results), len(cache), sum(len(data[i]) for i in cache)


def main(trial_path, improved_path):
    original = _load("original_trial", trial_path)
    candidate = _load("new_method", improved_path)
    saved = []

    def check(tag, payload):
        expected = _reference(payload)
        direct = original.direct(payload)
        observed = candidate.improved(payload)
        _same(tag + " direct", direct, expected)
        _same(tag + " improved", observed, expected)
        saved.append((tag, expected, direct, observed))
        return observed

    for tag, payload in _small():
        print(tag, len(check(tag, payload)), "answers")
    for tag, payload in _limits():
        print(tag, len(check(tag, payload)), "answers")

    data, requests = _tile_job()
    base = check("tile order", ("signal", data, requests))
    indices = tuple(range(len(requests)))
    for step in (1, 2, 3, 5, 7, 11):
        order = tuple(i for k in range(step) for i in indices[k::step])[::-1]
        shuffled = tuple(requests[i] for i in order)
        got = check(f"tile permutation {step}", ("signal", data, shuffled))
        _same("permuted result", got, tuple(base[i] for i in order))
    print("tile orders", 7, "requests per order", len(requests))

    answers = []
    for split in (False, True):
        payload = _packets(split)
        _, data, requests = payload
        tag = "split" if split else "whole"
        answers.append(check(tag, payload))
        memo, reads, chars = _memoized_cards(data, requests)
        _same(tag + " cached", memo, answers[-1])
        print(tag, "memoized paragraphs", reads, "source characters", chars)
    _same("split invariance", answers[0], answers[1])
    copies = sum(abs(len(old) - len(new)) - 1 for old, new in _packets(False)[2])
    common_chars = sum(map(len, data[:6]))
    slip_chars = sum(map(len, data[6:]))
    print("predicted local copies", copies, "paragraphs", copies * 6 + 8,
          "source characters", copies * common_chars + slip_chars)
    print("predicted shared paragraphs", len(data), "source characters",
          common_chars + slip_chars)

    for tag, expected, direct, observed in saved:
        _same(tag + " retained direct", direct, expected)
        _same(tag + " retained improved", observed, expected)
    print("passed", len(saved), "batches", sum(len(s[1]) for s in saved),
          "answers per method, checked again after subsequent calls")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("expected trial.py then improved.py")
    main(*sys.argv[1:])
