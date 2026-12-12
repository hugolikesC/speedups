"""Compare exact product-distance thresholds. Run beside modular.py.

decide(xs, ys, n, t) takes sized sequences or a single int for xs.
It returns one Boolean per product, with common modulus 2**n and threshold t.
All arithmetic uses plain Python integers. There is no result cache.
"""
import argparse
import csv
import sys
from functools import partial
from operator import mul
from random import Random
from statistics import median
from time import process_time_ns as clock

from modular import _guarded_threshold, distance_at_least

WIDE = 4096
MIN_BITS = 512
MASK128 = (1 << 128) - 1


def native(xs, ys, n, t):
    """One mask and upper bound per request. Use the signed product directly."""
    m = 1 << n
    mask, top = m - 1, m - t
    if type(xs) is int:
        return [t <= ((xs * y) & mask) <= top for y in ys]
    return [t <= (p & mask) <= top for p in map(mul, xs, ys)]


def library(fn, xs, ys, n, t):
    if type(xs) is int:
        return [fn(xs, y, n, t) for y in ys]
    return [fn(x, y, n, t) for x, y in zip(xs, ys)]


def decide(xs, ys, n, t, *, word=0):
    """Exact width rule. Use word=64 or 128 to force one fixed-width screen."""
    shared = type(xs) is int
    if n < 0 or (not shared and len(xs) != len(ys)) or word not in (0, 64, 128):
        raise ValueError("Need n >= 0, matching lengths and a supported word")
    if len(ys) == 0:
        return []
    if n < 2 or (not word and n < MIN_BITS):
        return native(xs, ys, n, t)
    if not word and n < 2048 and (xs if shared else xs[0]).bit_length() <= 32:
        return native(xs, ys, n, t)
    if t <= 0:
        return [True] * len(ys)
    side = t.bit_length() < n - 1
    goal = t if side else (1 << (n - 1)) - t + 1
    if goal > t:  # Exactly a quarter of the modulus.
        side, goal = True, t
    if goal <= 0:
        return [False] * len(ys)
    k = min(word or (64 if goal.bit_length() <= 48 else 128), n - 1)
    ring = 1 << k
    if goal > ring // 2:
        if n < WIDE:
            return native(xs, ys, n, t)
        fn = _guarded_threshold if word else distance_at_least
        return library(fn, xs, ys, n, t)

    mask, upper = ring - 1, ring - goal
    retry = not word and k == 64
    if n < WIDE:
        m = 1 << n
        full, high = m - 1, m - t

    def fallback(x, y, r):
        if retry and r:
            r = ((abs(x) & MASK128) * (abs(y) & MASK128)) & MASK128
            if goal <= r <= MASK128 + 1 - goal:
                return side
        if not r:
            # Positive distances to a multiple or midpoint are at least 2**k.
            if not x or not y:
                return False
            v = (x & -x).bit_length() + (y & -y).bit_length() - 2
            return v < n if side else v == n - 1
        if n < WIDE:
            return t <= ((x * y) & full) <= high
        return _guarded_threshold(x, y, n, t)

    if shared:
        a = abs(xs) & mask
        if not a:
            # Remove the coefficient's power of two once for the entire batch.
            j = n - (xs & -xs).bit_length() + 1
            if not xs or j <= 0:
                return [False] * len(ys)
            if j <= 128:
                low = (1 << j) - 1
                if side:
                    return [bool(y & low) for y in ys]
                mid = 1 << (j - 1)
                return [(y & low) == mid for y in ys]
        return [side if goal <= (r := (a * (abs(y) & mask)) & mask) <= upper
                else fallback(xs, y, r) for y in ys]
    return [side if goal <= (r := ((abs(x) & mask) * (abs(y) & mask)) & mask) <= upper
            else fallback(x, y, r) for x, y in zip(xs, ys)]


METHODS = dict(native=native, band=partial(library, _guarded_threshold),
               lab=partial(library, distance_at_least), one64=partial(decide, word=64),
               one128=partial(decide, word=128), rule=decide)


def truth(xs, ys, n, t):
    """Independent signed distance to the nearest multiple, ties rounded up."""
    half = (1 << n) >> 1
    if type(xs) is int:
        xs = [xs] * len(ys)
    products = (x * y for x, y in zip(xs, ys))
    return [abs(p - (((p + half) >> n) << n)) >= t for p in products]


def check():
    count = 0

    def verify(xs, ys, n, t):
        nonlocal count
        expected = truth(xs, ys, n, t)
        for name, fn in METHODS.items():
            actual = fn(xs, ys, n, t)
            if actual != expected or any(type(v) is not bool for v in actual):
                raise AssertionError((name, n, t))
        count += len(ys)

    for n in range(7):
        m = 1 << n
        items = tuple(range(-m, m + 1))
        for t in (-1, 0, 1, m // 3, m // 2, m // 2 + 1):
            for x in items:
                verify(x, items, n, t)
    for n in (63, 64, 65, 127, 128, 129, 255, 511, 512, 513, 2047, 2048, 4095, 4096, 4097):
        m, h = 1 << n, 1 << (n - 1)
        a = (m // 3) | 1
        inv = pow(a, -1, m)
        for t in (1, (1 << 47) + 39, 1 << 63, (1 << 63) + 1,
                  h // 3, h // 2, h - 1, h, h + 1):
            targets = (0, 1, -1, t - 1, t, t + 1, h - 1, h, h + 1, 1 + (1 << 64), 1 + (1 << 128))
            ys = tuple(((r * inv) % m) - m for r in targets)
            verify(-a, ys, n, t)
            verify(ys, (a + m,) * len(ys), n, t)
            verify((0, 1, 2, 4), (a, h // 2, h // 2, h // 2), n, t)
        for t in (1, h):
            verify(1 << (n - 3), (0, -2, 4, 8, 12, 15), n, t)
    verify((), (), 512, 12)
    for args in ((3, (1,), -1, 0), ((1,), (2, 3), 64, 12)):
        try:
            decide(*args)
        except ValueError:
            continue
        raise AssertionError("Invalid arguments accepted")
    for n in (64, 512, 4096):
        for label in ("small", "aligned", "miss64", "miss128", "inverse"):
            if n == 64 and label != "small":
                continue
            pairs = []
            for _, tasks in grid(n, label, 789 + n):
                seen = []
                for xs, ys, bits, t in tasks:
                    verify(xs, ys, bits, t)
                    seen += list(zip([xs] * len(ys) if type(xs) is int else xs, ys))
                pairs.append(sorted(seen))
            if pairs[0] != pairs[1]:
                raise AssertionError("Unpaired inputs")
    return count


def grid(n, case, seed):
    rng = Random(seed)
    half = 1 << (n - 1)
    t = (1 << 47) + 39 if n >= 64 else (1 << (n // 2 - 1)) + 1
    if case == "half":
        t = half - (1 << (34 if n >= 64 else n // 2 - 1))
    elif case == "middle":
        t = half // 3
    elif case == "partial":
        t = 1 << 62
    elif case == "wide":
        t = 1 << (n // 8)

    def draw(bits):
        return (1 << (bits - 1)) | rng.getrandbits(bits - 1)

    k = {"miss64": 64, "miss128": 128}.get(case, 0)
    if k:
        u = rng.getrandbits(k) | 1
        v = pow(u, -1, 1 << k)
        a = [draw(n - k) << k | u for _ in range(8)]
        b = [draw(n - k) << k | v for _ in range(8)]
    elif case == "inverse":
        a = [draw(n) | 1 for _ in range(8)]
        m = 1 << n
        b = [max(v, m - v) for v in (pow(x, -1, m) for x in a)]
    elif case == "aligned":
        a = [draw(53) << (n - 53) for _ in range(8)]
        b = [draw(53) << (n - 53) for _ in range(8)]
    else:
        a = [draw(16 if case == "skinny" else n) for _ in range(8)]
        b = [draw(n) for _ in range(8)]
    a = tuple(-x if i & 2 else x for i, x in enumerate(a))
    b = tuple(-x if i & 1 else x for i, x in enumerate(b))
    if len(set(a)) != 8 or len(set(b)) != 8:
        raise AssertionError("Expected eight distinct inputs on each axis")
    # Rows and cyclic diagonals cover the identical 64 signed products.
    yield "shared", [(x, b, n, t) for x in a]
    yield "fresh", [(a[i:] + a[:i], b, n, t) for i in range(8)]


def anchor():
    """The original 12 signed pairs with one new coefficient per item."""
    rng = Random(354293)
    n = 131072
    high = 1 << (n - 1)
    pairs = [(high | rng.getrandbits(n - 1), -(high | rng.getrandbits(n - 1)))
             for _ in range(12)]
    a, b = zip(*pairs)
    return [(a, b, n, (1 << 47) + 39)]


def coverage(tasks):
    """Count opportunities independently of which path a method selected."""
    hits = [0, 0, 0]
    for xs, ys, n, t in tasks:
        goal = min(t, (1 << (n - 1)) - t + 1)
        for x, y in zip([xs] * len(ys) if type(xs) is int else xs, ys):
            v = (abs(x) & MASK128) * (abs(y) & MASK128)
            for i, bits in enumerate((64, 128)):
                ring = 1 << min(bits, n - 1)
                r = v & (ring - 1)
                if goal <= r <= ring - goal:
                    hits[i] += 1
                    break
            else:
                hits[2] += r == 0 and goal <= ring // 2
    return hits


def stream(n, shared, trial):
    """New signed inputs at each round, regenerated identically per method."""
    rng = Random(7421 + n + trial)
    high = 1 << (n - 1)

    def draw(sign):
        x = high | rng.getrandbits(n - 1)
        return -x if sign else x

    requests = []
    for j in range(8):
        a = draw(j & 1) if shared else tuple(draw(i & 2) for i in range(8))
        b = tuple(draw(i & 1) for i in range(8))
        requests.append((a, b, n, (1 << 47) + 39))
    return requests


def measure(source, seed):
    generated = callable(source)
    counts = [0] * 5
    order = list(METHODS)
    Random(seed).shuffle(order)
    loops = {}
    times = {name: [] for name in order}
    # A separate calibration pass then six balanced rotations. Each method
    # gets a fixed number of complete batches per round.
    for trial in range(-1, len(order)):
        if generated or trial < 0:
            tasks = source(trial) if generated else source
            expected = [truth(*args) for args in tasks]
            size = sum(map(len, expected))
        if trial == 0 or (generated and trial > 0):
            row = [size, sum(map(sum, expected)), *coverage(tasks)]
            counts = [u + v for u, v in zip(counts, row)]
        for name in order[trial:] + order[:trial]:
            fn = METHODS[name]
            repeats = loops.get(name, 1)
            start = clock()
            for _ in range(repeats):
                actual = [fn(*args) for args in (source(trial) if generated else tasks)]
            elapsed = clock() - start
            if actual != expected:
                raise AssertionError((name, seed))
            if trial < 0:
                loops[name] = max(1, min(128, 200000 // max(1, elapsed)))
            else:
                times[name].append(elapsed / (repeats * size))
    return counts, times, loops


def samples():
    for n in (8, 16, 32, 64, 128, 256, 384, 512, 768, 1024, 2048, 4096, 8192, 16384):
        cases = ["small", "half", "middle"]
        if n in (512, 4096, 16384):
            cases += ["partial", "miss64", "miss128", "inverse", "aligned", "skinny", "wide"]
        for i, case in enumerate(cases):
            streams = list(grid(n, case, 397 + n))
            for mode, tasks in (streams[::-1] if i % 2 else streams):
                yield n, case, mode, tasks
            if case == "small" and n in (64, 256, 512, 768, 1024, 2048, 4096, 16384):
                single = [(a, (y,), n, t) for a, ys, _, t in streams[0][1] for y in ys]
                yield n, case, "single", single
        if n in (64, 512, 4096, 16384):
            for mode in ("shared", "fresh"):
                yield n, "stream", mode, partial(stream, n, mode == "shared")
    yield 131072, "anchor", "fresh", anchor()


def benchmark(raw):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    head = ["bits", "case", "mode", "pairs", "true", "hit64", "extra128", "zero"]
    if raw:
        writer.writerow(head + ["method", "loops", "median_ns", *(f"r{i}_ns" for i in range(1, 7))])
    else:
        writer.writerow(head + [k + "_ns" for k in METHODS])
    for n, case, mode, tasks in samples():
        counts, times, loops = measure(tasks, 601 + n)
        row = [n, case, mode, *counts]
        if raw:
            for k in METHODS:
                writer.writerow(row + [k, loops[k], round(median(times[k]), 1),
                                       *(round(t, 1) for t in times[k])])
        else:
            writer.writerow(row + [round(median(times[k]), 1) for k in METHODS])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--check", action="store_true", help="verify without timing")
    options.add_argument("--raw", action="store_true", help="include each timing round in CSV")
    args = parser.parse_args()
    if args.check:
        print("Verified decisions per method", check())
    else:
        benchmark(args.raw)
