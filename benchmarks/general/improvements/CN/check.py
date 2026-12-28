"""Differential checks using two reviewed modules passed on the command line."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import gcd
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def resolved(payload, previews):
    kind, _, initial, edits = payload
    s = list(initial)
    unique = {}
    for (field, value), preview in zip(edits, previews):
        s[field] = value
        arg = s[1 + s[0]]
        if kind == "lines":
            key = arg, s[4 + s[4]] if s[4] else 0
        elif kind == "servers":
            extra = s[5 + s[0]] if s[4] else None
            key = (arg + 1, None) if extra == 0 else (arg, extra)
        else:
            key = arg, s[5] if s[4] else 0, s[7] if s[6] else 0
        if key in unique:
            assert exact(unique[key], preview)
        unique[key] = preview
    return unique


def heap_work(jobs, unique):
    # Derive counts from the first appearance of the extra worker in
    # each complete reference reply. Include independent single plans.
    n = len(jobs)
    ends = [i + 1 for i, (a, d) in enumerate(jobs) if a + d]
    limit = 1 + sum(i < n for i in ends) if n else 0
    largest = max(count for count, _ in unique)
    scan = ends[largest - 1] if largest <= len(ends) else n
    groups = {}
    for (count, start), answer in unique.items():
        if count < limit:
            groups.setdefault(count, {})[start] = answer

    replacements = pushes = copies = 0
    for count, variants in groups.items():
        head = ends[count - 1]
        if len(variants) == 1:
            replacements += n - head
            pushes += int(None not in variants)
            continue
        forks = set()
        trunk = head
        for start, reply in variants.items():
            first = next((i for i, (w, _) in enumerate(reply) if w == count), n)
            trunk = max(trunk, first)
            if first < n:
                forks.add((first, reply[first][1]))
        replacements += trunk - head
        for i, _ in forks:
            pushes += 1
            replacements += n - i - 1
            copies += count + i
    return (f"heap replacements {n * len(unique)} vs {replacements}, "
            f"new pushes {pushes}, heapify items {sum(groups)}, "
            f"fork copy slots {copies}, free-worker scan {scan}")


def report(label, payload, previews):
    # Work formulas apply to the reported profiles, including their setup.
    kind, data, _, edits = payload
    unique = resolved(payload, previews)
    if kind == "lines":
        span = sum(data) + len(data)
        unit = gcd(*(w + 1 for w in data)) if span > 16 * len(data) else 1
        span //= unit
        dense = span <= 16 * len(data)
        assert min(data) > 0
        assert all(w > data[0] and w + 1 > d >= 0 for w, d in unique)
        searches = sum(map(len, unique.values()))
        cells = {((w + 1) // unit, (w + 1 - d) // unit): v
                 for (w, d), v in unique.items()}
        lookups = sum(len(v) for (first, _), v in cells.items() if first < span)
        mode = "table reads" if dense else "binary searches"
        detail = (f"rival searches {searches}, new {mode} {lookups}, "
                  f"inverse slots {2 * span + 1 if dense else 0}, "
                  f"prefix entries {len(data) + 1}, unit {unit}, layouts {len(cells)}")
    elif kind == "servers":
        detail = heap_work(data, unique)
    else:
        assert all(abs(o) < 255 and l < 255 for l, o, f in unique)
        feedback = [(o, f) for l, o, f in unique if f]
        bounded = sum(abs(o) + 32 * abs(f) <= 256 for o, f in feedback)
        detail = (f"feedback pixels {len(feedback) * len(data)}, "
                  f"padded lookups {bounded * len(data)}, "
                  f"extra table bytes {512 * len({l for l, _, _ in unique})}, "
                  f"translations {len(unique) - len(feedback)}")
    print(label, len(edits), "edits,", len(unique), "resolved keys,", detail)


def problems():
    page = (0, 10, 15, 31, 0, 1, 3)
    crew = (0, 2, 3, 4, 1, 1, 5, 9)
    gray = (0, 1, 4, 255, 1, 0, 1, 7)
    for kind, initial in (("lines", page), ("servers", crew), ("gray", gray)):
        empty = b"" if kind == "gray" else ()
        yield "no edits", (kind, empty, initial, ())
        yield "empty", (kind, empty, initial, ((0, 0), (0, 1), (4, 0)))

    edits = ((0, 0), (4, 1), (4, 2), (0, 1), (5, 0), (4, 1), (0, 0), (1, 99))
    for sizes in ((10,), (2, 7), (7, 1, 7, 2, 7), (0, 0, 9, 0, 0, 2)):
        yield "wrap boundaries", ("lines", sizes, page, edits)
    for sizes in product((1, 2, 4), repeat=4):
        sweep = tuple((1, w) for w in range(4, 22)) + ((4, 1), (1, 5), (1, 6))
        yield "small wrap", ("lines", sizes, page, sweep)
    sizes = (1000, 2, 730, 600, 17, 250, 2000, 2) * 4
    sweep = tuple((1, w) for w in range(2001, 5000, 53))
    yield "loss sparse", ("lines", sizes, (0, 2050, 4100, 3200, 0, 1, 3), sweep)

    sizes = (63, 127, 191, 255) * 8
    sweep = tuple((1, w) for w in range(256, 448))
    yield "aligned widths", ("lines", sizes, (0, 256, 512, 768, 0, 1, 3), sweep)
    yield "unit boundary", ("lines", (63,) * 6, (0, 63, 128, 256, 0, 1, 3),
                            ((1, 63), (1, 64), (1, 127), (4, 1), (4, 2), (1, 128)))
    yield "sparse cells", ("lines", (63, 4095, 127) * 6, (0, 4096, 8192, 16384, 0, 1, 3),
                           ((1, 4095), (1, 4096), (1, 4159), (4, 1), (4, 2), (1, 4256)))

    changes = ((0, 0), (5, 0), (4, 0), (1, 1), (4, 1), (5, 1), (5, 2),
               (1, 2), (0, 2), (0, 1), (1, 9), (0, 0), (1, 2), (4, 0))
    for durations in product((0, 1, 3), repeat=4):
        jobs = tuple(zip((0, 0, 1, 1), durations))
        yield "ties", ("servers", jobs, crew, changes)
    yield "idle workers", ("servers", ((0, 0),) * 6, crew, changes)
    yield "trailing zero", ("servers", ((0, 2), (0, 0), (0, 0)), crew, changes)
    gap = ((0, 40), (0, 40)) + tuple((80 + i, i % 7) for i in range(16))
    starts = tuple((5, s) for s in range(1, 41)) + ((5, 999), (4, 0))
    yield "shared arrival", ("servers", gap, crew, starts)
    # The new worker always starts before the regular pair and after
    # arrival, so every distinct start forces a different finish.
    yield "loss early forks", ("servers", ((0, 60),) * 32, crew, starts[:-2])

    pixels = bytes(range(256)) + b"\xff\x00\x7f\x80"
    offsets = ((5, -255), (5, 255), (5, 0), (7, 0), (5, -254), (5, 254),
               (0, 2), (5, 0), (7, 8), (0, 0), (5, -32), (7, 7),
               (5, 32), (5, 33), (7, 1), (6, 0), (4, 0), (6, 1))
    yield "clipping", ("gray", pixels, gray, offsets)
    levels = tuple((1, k) for k in (1, 2, 3, 7, 8, 16, 127, 128, 254, 255, 256, 513))
    yield "round trips", ("gray", pixels, gray, levels + ((7, 0),) + levels)
    yield "compiled steps", ("gray", bytes(range(256)) * 13, gray,
                             ((5, 32), (5, -32), (0, 1), (7, 8), (5, 0), (7, 1)))
    yield "uniform tails", ("gray", pixels, gray, ((5, -255), (5, -256), (0, 2),
                           (5, 255), (5, 256), (5, 0), (5, 1), (0, 1), (5, -255)))
    yield "loss clipped", ("gray", pixels, gray, tuple((5, x) for x in range(33, 55)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Pass the original program and the independent rival.")
    original = load("preview_original", sys.argv[1])
    rival = load("preview_rival", sys.argv[2])
    methods = (original.strong, original.optimized, rival.competitor, improved)
    streams = replies = 0
    saved = []

    def verify(name, payload, display):
        nonlocal streams, replies
        expected = original.direct(payload)
        for run in methods:
            result = run(payload)
            if not exact(result, expected):
                raise AssertionError((name, run.__name__, payload, result, expected))
        if display:
            report(name, payload, expected[0])
            saved.append((result, expected))
        streams += 1
        replies += len(expected[0])

    for seed in (1, 2):
        for name, payload in original.cases(seed).items():
            verify(f"seed {seed} {name}", payload, True)
    for name, payload in problems():
        verify(name, payload, name.startswith("loss") or name in ("shared arrival", "aligned widths"))
    for result, expected in saved:
        assert exact(result, expected)
    print("all five methods agree on", streams, "streams and", replies, "previews")


if __name__ == "__main__":
    main()
