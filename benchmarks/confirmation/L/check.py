"""Exercise every dispatch path. Optionally run the public audit and comparison."""
import argparse
from hashlib import sha256, shake_256
from itertools import chain, repeat
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

import candidate


def ticks(spans):
    """Supply deterministic pairs of clock readings to exercise each branch."""
    now = 0
    for span in chain(spans, repeat(0)):
        yield now
        now += span
        yield now


def exercise(labels, projected, spans, prefix, fault=None):
    # Distinct row identities make the exact original call order observable.
    rows = [[k] if projected else (k,) for k in labels]
    original = tuple(rows)
    positions = {id(row): i for i, row in enumerate(rows)}
    key = (lambda row: row[0]) if projected else None
    first = {}
    for i, k in enumerate(labels):
        first.setdefault(k, i)
    calls = list(range(prefix)) + [i for i in first.values() if i >= prefix]
    trace = []
    specials = (None, False, 0, b"", (), NotImplemented)
    answers = [specials[i] if i < len(specials) else (i,) for i in range(len(rows))]

    def compute(row):
        i = positions[id(row)]
        trace.append(i)
        if fault and i == fault[0]:
            raise fault[1]
        return answers[first[row[0]]]

    with patch.object(candidate, "clock", ticks(spans).__next__):
        try:
            values, count = candidate.run(compute, rows, key=key)
        except Exception as exc:
            if fault is None or exc is not fault[1]:
                raise
            calls = calls[:calls.index(fault[0]) + 1]
        else:
            assert fault is None
            assert type(count) is int and count == len(trace)
            assert type(values) is list and len(values) == len(labels)
            assert all(v is answers[first[k]] for v, k in zip(values, labels))
    assert trace == calls, (trace[:20], calls[:20])
    assert len(rows) == len(original)
    assert all(r is x and len(r) == 1 and r[0] is k
               for r, x, k in zip(rows, original, labels))


def cycles():
    for kind in (str, bytes, int):
        for period in (1, 2, 5, 8):
            for broken in (False, True):
                labels = [i % period for i in range(160)]
                if broken:
                    labels[-1] = period
                text = [str(i + 10000) for i in labels]
                rows = [x.encode() for x in text] if kind is bytes else list(map(kind, text))
                for spans, prefix in (((5000,), period), ((100, 9600), 13)):
                    seen = []

                    def observe(x):
                        seen.append(x)
                        return int(x) - 10000

                    with patch.object(candidate, "clock", ticks(spans).__next__):
                        out, calls = candidate.run(observe, rows)
                    assert out == labels
                    expected = rows[:prefix] + (rows[-1:] if broken else [])
                    assert len(expected) == calls == len(seen)
                    assert all(x is y for x, y in zip(seen, expected))

    # A callback failure while filling the first period must escape unchanged.
    error = StopIteration("cycle interrupted")

    def stop(x):
        if x == 2:
            raise error
        return x

    with patch.object(candidate, "clock", ticks((5000,)).__next__):
        try:
            candidate.run(stop, [0, 1, 2, 3] * 32)
        except StopIteration as exc:
            assert exc is error
        else:
            raise AssertionError("cycle callback failure suppressed")


def check():
    cycles()
    pattern = [4, 4, 4, 1, 4, 4, 3, 4, 4, 1, 4, 1, 4] + [4] * 116
    for i in (13, 15, 80, 128):
        pattern[i] = i
    a, b = float("nan"), float("nan")
    collisions = [i * sys.hash_info.modulus for i in range(47)] * 29
    for projected in (False, True):
        for n in (0, 1, 15, 16, 75):
            exercise([0] * n, projected, (100,), n)
        exercise(pattern, projected, (100, 120), 129)
        exercise(pattern, projected, (100, 9600), 13)
        exercise(pattern, projected, (100, 9600, 0, 1000000), 129)
        exercise([1] * 129, projected, (5000,), 1)
        exercise([1] * 129, projected, (100, 9600), 13)
        exercise([a, b, a, 0, False, -1, -2, None] * 24, projected, (5000,), 1)
        exercise(list(range(23)) * 17, projected, (5000, 0, 9600), 13)
        exercise(collisions, projected, (5000, 0, 9600), 13)
        for i in (0, 12, 13, 80, 128):
            for error in (KeyError, StopIteration):
                data = pattern.copy()
                data[i] = -1
                exercise(data, projected, (100, 9600), 13, (i, error("stop")))

    def interrupted(i):
        if i == 42:
            raise StopIteration("interrupted projection")
        return i % 3

    with patch.object(candidate, "clock", ticks((5000,)).__next__):
        try:
            candidate.run(lambda x: x % 3, list(range(100)), interrupted)
        except RuntimeError:
            pass
        else:
            raise AssertionError("truncated projection accepted")


def digest_cases():
    def digest(data):
        return sha256(data).digest()

    for name, unique in (("cycle", 4), ("distinct", 160)):
        blocks = [shake_256(bytes([i])).digest(8192) for i in range(unique)]

        def inputs(bank=blocks):
            return [memoryview(bank[i % len(bank)]).tobytes() for i in range(160)]

        yield name, digest, inputs, None


def benchmark():
    from compare import FIXED, HERE, SEEDS, load, measure, summarize, verify_order
    policies = {k: load(HERE / k / "candidate.py").run for k in "EF"}
    policies["positions"] = candidate.run
    methods = {**FIXED, **policies}
    print("seed     method       best     direct    worst    sum ms")
    for seed in SEEDS:
        rng = Random(seed)
        rows = []
        for group in "IJKLMNOPQ":
            for case in load(HERE / group / "cases.py").cases(seed):
                rows.append(measure(case, methods, rng))
        verify_order(rows, methods, seed)
        for name, p in summarize(rows, policies)["policies"].items():
            print(f"{seed}  {name:10} {p['vs_best_geomean']:8.4f}"
                  f" {p['vs_direct_geomean']:9.4f} {p['vs_best_worst']:8.4f}"
                  f" {p['sum_median_ns']/1e6:9.3f}")

    print("Separate digest checks in microseconds")
    print("case      ", " ".join(f"{name:>10}" for name in methods))
    rows = [measure(case, methods, Random(42)) for case in digest_cases()]
    for r in summarize(rows, policies)["cases"]:
        print(f"{r['case']:10}", " ".join(f"{r['ns'][k]/1000:10.1f}" for k in methods))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, help="path to benchmarks/universal")
    parser.add_argument("--bench", action="store_true", help="measure the public cases")
    args = parser.parse_args()
    if args.bench and not args.public:
        parser.error("--bench requires --public")
    if not __debug__:
        parser.error("run with assertions enabled")
    check()
    print("Local checks passed on", sys.version.split()[0])
    if args.public:
        sys.path.insert(0, str(args.public.resolve()))
        from S.check import audit
        print("Public audit", audit(candidate.run))
        if args.bench:
            benchmark()
