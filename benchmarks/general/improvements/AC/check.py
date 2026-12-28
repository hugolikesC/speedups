"""Differential tests. Pass the two inspected source files as arguments."""

import importlib.util
import sys
from itertools import product
from random import Random

from improved import improved


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(payload):
    kind, data, config, queries = payload
    out = []
    for token, a, b in queries:
        part = data[a:b]
        answer = 0
        if kind == "stock":
            for x in reversed(part):
                answer = max(0, answer + 128 - x)
        elif kind == "width":
            answer = sum(config[p][x] for p, x in zip(b"\0" + part, part))
        else:
            peak = -1
            for x in reversed(part):
                peak = max(peak, x)
                answer = max(answer, peak - x)
        out.append((token, answer))
    return tuple(out)


def exact(got, expected):
    return (type(got) is tuple and got == expected
            and all(type(pair) is tuple and type(pair[0]) is int
                    and type(pair[1]) is int for pair in got))


def inputs():
    yield "empty", b"", ()
    yield "only empty", b"", ((-1, 0, 0), (2, 0, 0))
    yield "no requests", b"abc", ()
    data = bytes((255, 127, 128, 129, 0, 255, 0, 0, 255, 255, 2))
    yield "ordered disjoint", data, ((2, 0, 0), (2, 0, 3), (-1, 3, 4),
                                     (0, 6, 10), (2, 11, 11))
    yield "cut at an end", data, ((9, 3, 9), (9, 1, 5), (-3, 0, 3),
                                  (2, 3, 3), (9, 0, 3), (2, 2, 4))
    yield "interleaved", data, ((8, 5, 10), (8, 0, 4), (8, 7, 11),
                                 (0, 1, 4), (2, 4, 5), (0, 2, 2))
    yield "same span", data, tuple((i % 2, 0, len(data)) for i in range(75))
    yield "saturation", bytes((0, 255)) * 90, tuple(
        (i, 88 - i, 92 + i) for i in range(89))
    data = bytes(range(256)) * 3
    yield "boundaries", data, tuple(
        (i % 5, a, a + length)
        for i, a in enumerate((512, 31, 0, 63, 128, 64, 129, 225, 255))
        for length in (0, 1, 63, 64, 65, 127, 128, 129, 256))
    yield "chain", data, tuple((0, x, x + 7) for x in range(760, -1, -5))
    for size in range(1, 5):
        queries = tuple((a - b, a, b) for b in range(size, -1, -1)
                        for a in range(b + 1))
        for seq in product((0, 127, 128, 255), repeat=size):
            yield f"all spans {seq}", bytes(seq), queries
    for seed in (1, 2):
        rng = Random(seed)
        for job in range(30):
            n = rng.randrange(1, 401)
            data = bytes(rng.randrange(256) for _ in range(n))
            q = []
            for i in range(rng.randrange(1, 76)):
                a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                q.append((rng.randrange(-3, 4), a, b))
            q += q[::5]
            rng.shuffle(q)
            yield f"random {seed} {job}", data, tuple(q)

            pivot = rng.randrange(n)
            common = tuple((i % 7, rng.randrange(pivot + 1), rng.randrange(pivot + 1, n + 1))
                           for i in range(23))
            yield f"common cut {seed} {job}", data, common

    # A short request repeatedly forces a new greedy group even though the
    # long requests all run to the same end.
    data = bytes((x * 73 + 19) % 256 for x in range(2048))
    q = tuple((i % 3, 2 * i, b) for i in range(32)
              for b in (2 * i + 2, len(data)))
    yield "long suffixes", data, q


def coverage(queries):
    """Count requested lengths, greedy group lengths and distinct positions."""
    ranges = sorted(((a, b) for _, a, b in queries if a < b),
                    key=lambda pair: pair[0])
    total = greedy = union = limit = bound = span_end = 0
    for a, b in ranges:
        total += b - a
        union += max(0, b - max(a, limit))
        limit = max(limit, b)
        if a >= bound:
            greedy += b - a
            bound = span_end = b
        else:
            greedy += max(0, b - span_end)
            span_end = max(span_end, b)
            bound = min(bound, b)
    return total, greedy, union


def main(trial, rival):
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    batches = pairs = 0
    saved = []
    failures = []

    def compare(name, payload, retain=False):
        nonlocal batches, pairs
        expected = oracle(payload)
        batches += 1
        pairs += len(expected)
        for method in methods:
            try:
                actual = method(payload)
                if not exact(actual, expected):
                    failures.append((name, method.__name__, "value, order or type"))
                if retain:
                    saved.append((name, method.__name__, actual, expected))
            except Exception as exc:
                failures.append((name, method.__name__, repr(exc)))

    print("case, requested bytes, greedy group bytes, union bytes")
    for seed in (1, 2):
        for label, payload in trial.cases(seed).items():
            name = f"seed {seed} {label}"
            compare(name, payload, True)
            print(name, *coverage(payload[3]), sep=", ")

    font = tuple(bytes((31 * a + 37 * b + 9) % 256 for b in range(256))
                 for a in range(256))
    for label, data, queries in inputs():
        if label == "long suffixes":
            counts = coverage(queries)
            if counts != (64608, 64544, 2048):
                raise AssertionError(counts)
            print(label, *counts, sep=", ")
        for kind in ("stock", "width", "rise"):
            compare(f"{kind} {label}", (kind, data, font if kind == "width" else None,
                                        queries))
    for name, method, actual, expected in saved:
        if not exact(actual, expected):
            failures.append((name, method, "saved reply"))
    print(batches, "batches,", pairs, "ordered answers per method,",
          len(methods), "methods,", len(saved), "saved replies")
    if failures:
        for detail in failures:
            print(*detail)
        raise AssertionError(f"{len(failures)} failures")
    print("All replies match the independent reference including types.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected the original program and the rival program.")
    main(load_module("original", sys.argv[1]), load_module("rival", sys.argv[2]))
