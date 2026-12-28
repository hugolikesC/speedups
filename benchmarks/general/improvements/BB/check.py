"""Check full answers against the two reviewed source files."""

import importlib.util
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare(want, got, path=()):
    if type(want) is not type(got):
        raise AssertionError((path, type(want), type(got)))
    if type(want) is tuple:
        if len(want) != len(got):
            raise AssertionError((path, len(want), len(got)))
        for j, (a, b) in enumerate(zip(want, got)):
            compare(a, b, path + (j,))
    elif want != got:
        raise AssertionError((path, want, got))


def costs(payload):
    """Shape counts, derived from the payload without inspecting solvers."""
    name, records, requests = payload
    longest = {}
    distinct = [set() for _ in records]
    returned = 0
    limit = max((n for _, n in requests), default=0)
    compact = any(n and len(s) > limit for s, n in requests)
    used = sorted({g for g, _ in records[:limit]})
    for settings, n in requests:
        returned += n
        if n:
            key = tuple(settings[g] for g in used) if compact else settings
            longest[key] = max(n, longest.get(key, 0))
        for seen, (g, _) in zip(distinct, records[:n]):
            seen.add(settings[g])

    lengths = sorted(longest.values(), reverse=True)
    unique = sum(lengths)
    cells = len(lengths) * max(lengths, default=0)
    if cells > 2 * unique:
        cells = start = 0
        while lengths:
            end = lengths[len(lengths) // 2]
            cells += (end - start) * len(lengths)
            lengths = [n for n in lengths if n > end]
            start = end
    pairs = sum(map(len, distinct))
    assert pairs <= unique <= cells <= 2 * unique <= 2 * returned
    report = f"E={returned} U={unique} D={pairs} cells={cells}"
    if name == "count":
        before = after = histograms = 0
        for seen, (_, value) in zip(distinct, records):
            size = len(value)
            before += size * len(seen)
            if len(seen) >= 16 and (len(seen) - 1) * size >= 256:
                histograms += 1
                after += size
            else:
                after += size * len(seen)
        report += f" histograms={histograms} byte_spans={before}->{after}"
    return report


def edges():
    yield "empty-batch", ("pack", ((0, 1),), ())
    yield "no-rows", ("title", (), (((), 0), ((), 0)))
    yield "empty-requests", ("count", ((0, b"x"),), (((5,), 0), ((6,), 0)))
    yield "one-row", ("pack", ((0, 13),), (((5,), 1), ((6,), 1), ((5,), 1)))
    yield "one-profile", (
        "title", ((1, "abcdef"), (0, ""), (1, "..."), (0, "a b  ")),
        tuple(((3, 3), n) for n in (1, 4, 2, 0, 4, 3)))
    yield "hidden-tail", (
        "pack", ((0, 13), (1, 8), (0, 19)),
        (((6, 4), 3), ((5, 4), 1), ((5, 4), 3), ((6, 4), 2)))
    yield "sparse-groups", (
        "pack", ((5, 0), (5, 2**80), (3, 9), (0, 42), (3, 2**62)),
        tuple(((3, 2, 4, 1 + j % 4, 8, 1 + j % 7), j % 6) for j in range(28)))
    yield "title-limits", (
        "title", ((2, ""), (0, "ABCD"), (1, "abc"), (2, "ABCDEF"), (0, " ...  ")),
        tuple(((3 + j, 3, 3 + (j % 4)), n)
              for j, n in enumerate((5, 4, 3, 2, 1, 4, 5, 0))))
    yield "byte-spectrum", (
        "count", ((1, bytes(range(256)) * 2), (0, b""), (0, b"\xff" * 320),
                  (1, b"\0\xff"), (0, b"\0" * 250)),
        tuple(((j, 255 - j), 5 if j % 3 else 3) for j in range(256)))
    yield "histogram-boundary", (
        "count", ((0, b"a" * 15), (0, b"b" * 16), (0, b"c" * 18), (0, b"d" * 256)),
        tuple(((97 + j,), 2 if j == 16 else 3 if j == 15 else 4) for j in range(17)))
    yield "skewed-lengths", (
        "title", tuple((j % 5, "silver lamp " * (1 + j % 7)) for j in range(257)),
        tuple((tuple(3 + (j * (g + 1)) % 61 for g in range(5)), n)
              for j, n in enumerate((1, 129, 2, 3, 257, 1, 4, 33, 3, 17, 1, 3, 2, 2, 1, 5))))
    yield "revisit-many-tags", (
        "pack", tuple((j % 2, j * 31) for j in range(32)),
        tuple(((2 + j % 20, 3), 32) for j in range(60)))
    yield "fresh-divisors", (
        "pack", tuple((i % 11, i * 13 + 5) for i in range(93)),
        tuple((tuple(2 + j + g for g in range(11)), 93) for j in range(37)))
    yield "long-logs-two-codes", (
        "count", tuple((0, bytes(range(256)) * 32) for _ in range(8)),
        (((0,), 8), ((255,), 8)))
    yield "unused-settings", (
        "title", ((0, "desk lamp"), (0, "wooden desk")),
        tuple(((5,) * 256 + (3 + j,), 2) for j in range(24)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected the reviewed trial.py and competitor.py arguments")
    trial = load("original", sys.argv[1])
    challenge = load("rival", sys.argv[2])
    methods = (trial.strong, trial.optimized, challenge.competitor, improved)
    cases = [(f"{seed}/{name}", payload) for seed in (1, 2)
             for name, payload in trial.cases(seed).items()]
    cases.extend(edges())
    failures = 0
    for label, payload in cases:
        expected = trial.direct(payload)
        print(label, costs(payload))
        for method in methods:
            try:
                compare(expected, method(payload))
            except Exception as exc:
                failures += 1
                print("FAIL", label, method.__name__, repr(exc))
    print("payloads", len(cases), "comparisons", len(cases) * len(methods),
          "failures", failures)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
