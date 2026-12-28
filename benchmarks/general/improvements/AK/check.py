"""Differential tests. Supply the two reviewed Python sources in the stated order."""

import importlib.util
from random import Random
import sys

from improved import improved


def load_reviewed(name, path):
    # Only run this checker with sources inspected beforehand. Import executes
    # top-level Python. The reviewed modules use standard-library helpers only.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, rows, spans = job
    answers = []
    for a, b in spans:
        if a == b:
            answers.append(None)
        elif kind == "audio":
            segment = rows[a:b]
            answers.append((max(map(abs, segment)), sum(x * x for x in segment)))
        elif kind == "jobs":
            t = 0
            for length, ready in rows[a:b]:
                t += max(0, ready - t) + length
            answers.append((sum(length for length, _ in rows[a:b]), t))
        else:
            mask = pixels = 0
            for cover, bits in rows[a:b]:
                pixels = (pixels & ~cover) | (bits & cover)
                mask |= cover
            answers.append((mask, pixels))
    return tuple(answers)


def exact(value):
    return type(value) is tuple and all(
        item is None or
        (type(item) is tuple and len(item) == 2 and
         type(item[0]) is int and type(item[1]) is int) for item in value)


def verify(methods, label, payload):
    expected = reference(payload)
    for method in methods:
        result = method(payload)
        if not exact(result) or result != expected:
            raise AssertionError((label, payload[0], method.__name__, expected, result))
    return len(expected)


def rows_for(n):
    big = 1 << 151
    full = (1 << 128) - 1
    samples = (0, big, -big, -3, 7, -7, 9, 1)
    jobs = ((0, -10), (0, 0), (1, -1), (0, big), (5, 6), (big, 2))
    paint = ((0, full), (1, 0), (1 << 127, full), (6, 5), (full, 0),
             (full ^ 1, 126), (1, 1), (0, 0))
    for name, values in (("audio", samples), ("jobs", jobs), ("paint", paint)):
        yield name, tuple(values[i % len(values)] for i in range(n))


def edge_sets():
    yield 0, ()
    yield 0, ((0, 0),) * 3
    yield 1, ((0, 1), (1, 1), (0, 0), (0, 1))
    yield 2, ((1, 2),) * 8
    yield 97, ((2, 3), (7, 7), (94, 95))
    yield 80, ((10, 37), (37, 37), (37, 72), (29, 64), (32, 70))
    yield 82, ((7, 45), (2, 61), (4, 50), (7, 45), (1, 80), (5, 81))
    yield 33, tuple((i, j) for i in range(34) for j in range(i, 34))
    yield 204, tuple((i, j) for i in range(3, 192, 6)
                     for j in range(i, 196, 6))
    yield 101, ((5, 53), (5, 29), (29, 77), (53, 77), (53, 101))
    yield 1201, ((1, 1000), (57, 1200), (300, 720), (45, 1171))
    yield 365, ((11, 124), (42, 320), (57, 170), (79, 315), (167, 361))
    yield 129, tuple((a, a + 3) for a in range(127))
    yield 65, tuple((a, a + 2) for a in range(64))
    for n in (7, 31, 32, 33, 63, 64, 65, 96):
        yield n, tuple((a, n - a) for a in reversed(range(n // 2))) + ((0, n),)


def fragmented(n):
    # One singleton per long request breaks greedy intersections. All long
    # spans miss the two largest samples, the latest job and the middle cut.
    end = n // 2 - 1
    spans = tuple(s for i in range(n // 8) for s in ((i, i + 1), (i, end)))
    spans += ((n - 1, n),)
    yield "audio", tuple(range(n)), spans
    yield "jobs", tuple((1, 3 * i) for i in range(n)), spans
    yield "paint", tuple((1 << (i % 64), i) for i in range(n)), spans


def count_fragmented(n, spans):
    # Structural counts from endpoints. Include all complete tiles, even
    # ones that no reply reads. Probe costs for audio are separate.
    size = max(1, n // len(spans))
    tiles = n // size
    stride = 1 << (tiles.bit_length().bit_length() - 1)
    groups = tiles // stride
    longest = max(b - a for a, b in spans) // size
    low = sum(tiles + 1 - (1 << k) for k in range(1, min(stride, longest).bit_length()))
    high = sum(groups + 1 - (1 << k) for k in range(1, (longest // stride).bit_length()))
    edges = original_edges = 0
    for a, b in spans:
        i, j = (a + size - 1) // size, b // size
        edges += b - a - size * max(0, j - i)
        i, j = (a + 31) // 32, b // 32
        original_edges += b - a - 32 * max(0, j - i)
    print("fragmented", n, "requests", len(spans),
          "direct_rows", sum(b - a for a, b in spans),
          "fixed_block_rows", 32 * (n // 32) + original_edges,
          "tile_rows", tiles * size, "edge_rows", edges, "level_joins", low + high)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected the original and rival module paths")
    trial = load_reviewed("original", sys.argv[1])
    challenge = load_reviewed("challenge", sys.argv[2])
    methods = (trial.direct, trial.strong, trial.optimized, challenge.competitor, improved)
    total = checks = 0
    saved = []
    for seed in (1, 2):
        for label, payload in trial.cases(seed).items():
            total += verify(methods, (seed, label), payload)
            checks += 1
            saved.append((improved(payload), reference(payload)))
            print("seed", seed, label, "replies", len(payload[2]),
                  "requested_rows", sum(b - a for a, b in payload[2]))
        draw = Random(seed).random
        for n in (5, 17, 48, 79, 113, 271):
            sets = (("audio", tuple(int(draw() * 401) - 200 for _ in range(n))),
                    ("jobs", tuple((int(draw() * 7), int(draw() * 200) - 50)
                                   for _ in range(n))),
                    ("paint", tuple((1 << int(draw() * 128), int(draw() * 256))
                                    for _ in range(n))))
            for q in (2, 7, 31, 100):
                spans = tuple(tuple(sorted((int(draw() * (n + 1)),
                                            int(draw() * (n + 1))))) for _ in range(q))
                for name, rows in sets:
                    total += verify(methods, (seed, n, q), (name, rows, spans))
                    checks += 1

    for n, spans in edge_sets():
        for kind, rows in rows_for(n):
            total += verify(methods, ("edges", n), (kind, rows, spans))
            checks += 1
    full = (1 << 128) - 1
    job = ("paint", tuple((full, i) for i in range(16)),
           ((0, 10), (5, 16), (9, 9), (2, 11)))
    total += verify(methods, "all overwrite", job)
    checks += 1
    # Long spans that a direct reverse scan answers in just two strokes.
    half = (1 << 64) - 1
    job = ("paint", tuple((half if i % 2 else full ^ half, i) for i in range(256)),
           tuple((a, a + 64) for a in range(193)))
    total += verify(methods, "two strokes suffice", job)
    checks += 1
    thirds = tuple(sum(1 << j for j in range(i, 128, 3)) for i in range(3))
    job = ("paint", tuple((thirds[i % 3], i) for i in range(256)), job[2])
    total += verify(methods, "just beyond the tail bound", job)
    checks += 1
    # Many conflicting partial writes with no saturation shortcut.
    for n in (8, 16, 35, 67):
        rows = tuple((3 << (i % 4), 31 if i % 3 else 0) for i in range(n))
        spans = tuple((a, b) for a in range(n) for b in range(a + 1, n + 1))
        total += verify(methods, ("overlap", n), ("paint", rows, spans))
        checks += 1
    for n in (256, 1024):
        for payload in fragmented(n):
            total += verify(methods, ("fragmented", n), payload)
            checks += 1
        count_fragmented(n, payload[2])
    assert all(exact(actual) and actual == expected for actual, expected in saved)
    print("PASS", checks, "payloads", total, "replies per method")


if __name__ == "__main__":
    main()
