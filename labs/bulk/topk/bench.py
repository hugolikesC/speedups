"""Small deterministic comparisons for exact weighted ranking, Python 3.10+."""

from __future__ import annotations

from heapq import nlargest
from statistics import median
from time import process_time_ns
from operator import mul
import platform
import random
import sys

if __package__:
    from .topk import Cut, FixedSubset, Records, _take_low
else:
    from topk import Cut, FixedSubset, Records, _take_low

WIDTH = 24
TRIALS = 5
QUERIES = 8


def median_us(functions, repeats):
    """Rotate trial order. Each value is CPU microseconds per call."""
    observations = [[] for _ in functions]
    for trial in range(-1, TRIALS):
        for position in range(len(functions)):
            j = (position + trial + 1) % len(functions)
            f = functions[j]
            start = process_time_ns()
            for _ in range(repeats):
                f()
            elapsed = process_time_ns() - start
            if trial >= 0:
                observations[j].append(elapsed / (repeats * 1000))
    return [median(group) for group in observations]


def fixture(n, count=QUERIES):
    rng = random.Random(7417 + n)
    rows = [rng.getrandbits(WIDTH) for _ in range(n)]
    eligible = rng.getrandbits(n) | rng.getrandbits(n)
    queries = [tuple(rng.randint(-7, 7) for _ in range(WIDTH))
               for _ in range(count)]
    return rows, eligible, queries


def reference(rows, w, mask, k):
    scores = [sum(a for j, a in enumerate(w) if code >> j & 1) for code in rows]
    order = sorted((i for i in range(len(rows)) if mask >> i & 1),
                   key=lambda i: (-scores[i], i))
    return [(i, scores[i]) for i in order[:k]]


def lookup(w):
    """Subset sums for eight fields in one byte."""
    values = [0]
    for a in w:
        values += [x + a for x in values]
    return values


class Baselines:
    """Specialized exact comparisons. Eligibility is prefiltered for free."""

    def __init__(self, rows, eligible):
        self.ids = [i for i in range(len(rows)) if eligible >> i & 1]
        self.rows = [rows[i] for i in self.ids]
        self.chunks = [(x & 255, (x >> 8) & 255, x >> 16) for x in self.rows]
        self.units = int.from_bytes(b"\x01" * len(self.rows), "little")
        self.spaced = tuple(int.from_bytes(bytes((x >> j) & 1 for x in self.rows), "little")
                            for j in range(WIDTH))

    def choose(self, scores, k, bias=0):
        order = nlargest(k, range(len(scores)), key=scores.__getitem__)
        return [(self.ids[i], scores[i] + bias) for i in order]

    def lut(self, w, k):
        a, b, c = lookup(w[:8]), lookup(w[8:16]), lookup(w[16:])
        scores = [a[i] + b[j] + c[z] for i, j, z in self.chunks]
        return self.choose(scores, k)

    def popcounts(self, w, k):
        # The fixture has |weight| <= 7, so three popcounts suffice.
        m0 = m1 = m2 = negative = bias = 0
        for j, a in enumerate(w):
            bit = 1 << j
            if a < 0:
                negative |= bit
                bias += a
                a = -a
            if a & 1:
                m0 |= bit
            if a & 2:
                m1 |= bit
            if a & 4:
                m2 |= bit
        scores = [((t := x ^ negative) & m0).bit_count() +
                  2 * (t & m1).bit_count() + 4 * (t & m2).bit_count()
                  for x in self.rows]
        return self.choose(scores, k, bias)

    def packed8(self, w, k):
        # This specialized baseline exploits sum(abs(w)) <= 168 < 256.
        # After subtracting the lower bound each row fits in one byte.
        bias = sum(x for x in w if x < 0)
        total = sum(map(mul, w, self.spaced)) - bias * self.units
        scores = total.to_bytes(len(self.rows), "little")
        result = []
        target = min(k, len(scores))
        value = max(scores, default=0)
        while len(result) < target:
            i = scores.find(value)
            while i >= 0:
                result.append((self.ids[i], value + bias))
                if len(result) == target:
                    return result
                i = scores.find(value, i + 1)
            value -= 1
        return result


def weight_trial(n, k):
    rows, eligible, weights = fixture(n)
    base = Baselines(rows, eligible)
    board = Records.from_rows(rows, WIDTH)
    fixed = FixedSubset(rows, WIDTH, eligible)
    methods = [base.lut, base.popcounts, base.packed8,
               lambda w, k: board.weigh(w).topk(k, eligible), fixed.topk]
    for w in weights:
        if sum(abs(x) for x in w) >= 256:
            raise AssertionError("byte overflow")
        expected = reference(rows, w, eligible, k)
        for method in methods:
            if method(w, k) != expected:
                raise AssertionError("ranking mismatch")
    functions = [lambda method=m: [method(w, k) for w in weights] for m in methods]
    repeats = 4 if n <= 256 else 1
    us = [x / QUERIES for x in median_us(functions, repeats)]
    return n, eligible.bit_count(), k, *us, min(us[:3]) / us[3], min(us[:3]) / us[4]


def sequence_trial(n, count):
    """All preparation charged to the tested methods. Free setup for packed8."""
    rows, eligible, weights = fixture(n, count)
    if len(set(weights)) != count:
        raise AssertionError("expected distinct weights")
    k = 8
    base = Baselines(rows, eligible)

    def packed8():
        return [base.packed8(w, k) for w in weights]

    def columns():
        board = Records.from_rows(rows, WIDTH)
        return [board.weigh(w).topk(k, eligible) for w in weights]

    def fixed():
        subset = FixedSubset(rows, WIDTH, eligible)
        return [subset.topk(w, k) for w in weights]

    methods = [packed8, columns, fixed]
    expected = [reference(rows, w, eligible, k) for w in weights]
    if not all(f() == expected for f in methods):
        raise AssertionError("sequence mismatch")
    us = median_us(methods, 1)
    return n, eligible.bit_count(), k, count, *us, us[0] / us[1], us[0] / us[2]


def filter_trial(n, k, sparse):
    rows, _, (w, *_) = fixture(n)
    board = Records.from_rows(rows, WIDTH)
    scores = board.weigh(w)
    ranked = scores.ranked()
    individual = [scores.score(i) for i in range(n)]
    order = sorted(range(n), key=individual.__getitem__, reverse=True)
    # The ordered scan gets prebuilt row bits and the direct heap gets
    # prelisted eligible row numbers. Neither setup is timed.
    ordering = [(1 << i, i, individual[i]) for i in order]
    rng = random.Random(996 + n)
    filters = []
    for _ in range(QUERIES):
        mask = rng.getrandbits(n)
        if sparse:
            for _ in range(5):
                mask &= rng.getrandbits(n)
        else:
            mask |= rng.getrandbits(n)
        filters.append((mask, [i for i in range(n) if (mask >> i) & 1]))

    def scan(mask, _):
        out = []
        for bit, i, score in ordering:
            if mask & bit:
                out.append((i, score))
                if len(out) == k:
                    break
        return out

    def heap(_, ids):
        chosen = nlargest(k, ids, key=individual.__getitem__)
        return [(i, individual[i]) for i in chosen]

    methods = [scan, heap, lambda m, _: scores.topk(k, m), lambda m, _: ranked.topk(k, m)]
    for mask, ids in filters:
        expected = reference(rows, w, mask, k)
        for method in methods:
            if method(mask, ids) != expected:
                raise AssertionError("filtered ranking mismatch")
    funcs = [lambda method=m: [method(a, b) for a, b in filters] for m in methods]
    us = [x / QUERIES for x in median_us(funcs, 4)]
    setup = median_us([scores.ranked], 4)[0]
    count = sum(len(ids) for _, ids in filters) / QUERIES
    return (n, "sparse" if sparse else "dense", count, k, len(ranked), setup,
            *us, min(us[:2]) / us[3])


def cut_trial(n, wide):
    """Exact unordered selection, including stable partial ties and full tie mask."""
    rows, _, (w, *_) = fixture(n)
    rng = random.Random(n + 1201)
    if wide:
        w = [rng.randint(-(1 << 30), 1 << 30) for _ in range(WIDTH)]
    scores = Records.from_rows(rows, WIDTH).weigh(w)
    ranked = scores.ranked()
    values = [sum(a for j, a in enumerate(w) if x >> j & 1) for x in rows]
    masks = {}
    for i, score in enumerate(values):
        masks[score] = masks.get(score, 0) | (1 << i)
    ordered = sorted(masks.items(), reverse=True)
    filters = [rng.getrandbits(n) | rng.getrandbits(n) for _ in range(QUERIES)]
    k = n // 4

    def scan(k, mask):
        above = 0
        left = min(k, mask.bit_count())
        if not left:
            return Cut(None, 0, 0, 0)
        for score, group in ordered:
            tied = mask & group
            count = tied.bit_count()
            if count >= left:
                return Cut(score, above, tied, above | _take_low(tied, left))
            above |= tied
            left -= count
        raise AssertionError("incomplete groups")

    methods = [scan, scores.cut, ranked.cut]
    for mask in filters:
        ids = sorted((i for i in range(n) if mask & (1 << i)),
                     key=lambda i: (-values[i], i))
        chosen = ids[:k]
        threshold = values[chosen[-1]]
        expected = Cut(threshold,
                       sum(1 << i for i in ids if values[i] > threshold),
                       sum(1 << i for i in ids if values[i] == threshold),
                       sum(1 << i for i in chosen))
        if not all(method(k, mask) == expected for method in methods):
            raise AssertionError("cut mismatch")

    funcs = [lambda m=m: [m(k, mask) for mask in filters] for m in methods]
    us = [x / QUERIES for x in median_us(funcs, 4)]
    # Include both group construction and the first cumulative-mask query.
    setup = median_us([lambda: scores.ranked().cut(k, filters[0])], 2)[0]
    return (n, "wide" if wide else "narrow", k, len(ordered), setup,
            *us, us[0] / us[1], us[0] / us[2])


def cold_trial(n):
    rows, _, (w, *_) = fixture(n)
    k = 8
    all_rows = (1 << n) - 1
    base = Baselines(rows, all_rows)

    def lut():
        a, b, c = lookup(w[:8]), lookup(w[8:16]), lookup(w[16:])
        scores = [a[x & 255] + b[(x >> 8) & 255] + c[x >> 16] for x in rows]
        return base.choose(scores, k)

    functions = [lut, lambda: base.popcounts(w, k),
                 lambda: Records.from_rows(rows, WIDTH).weigh(w).topk(k),
                 lambda: FixedSubset(rows, WIDTH).topk(w, k)]
    expected = reference(rows, w, all_rows, k)
    if not all(f() == expected for f in functions):
        raise AssertionError("one-shot mismatch")
    build = median_us([lambda: Records.from_rows(rows, WIDTH)], 3)[0]
    return n, k, build, *median_us(functions, 3 if n <= 256 else 1)


def emit(row):
    print("\t".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in row))


if __name__ == "__main__":
    print(f"# {platform.python_implementation()} {platform.python_version()} "
          f"{platform.machine()} {sys.platform}, CPU microseconds per query unless marked as setup or whole batch")
    sizes = (64, 256, 1024, 4096)
    print("# changing weights, fixed eligibility")
    print("rows\teligible\tk\tlut_us\tpop_us\tpacked8_us\tplanes_us\tfixed_us"
          "\tbest_over_planes\tbest_over_fixed")
    for n in sizes:
        for k in (1, 8):
            emit(weight_trial(n, k))
    print("# whole changing-weight batch including setup for planes and fixed")
    print("rows\teligible\tk\tqueries\twarm_packed8_us\tcold_planes_us\tcold_fixed_us"
          "\tpacked8_over_planes\tpacked8_over_fixed")
    for weight_count in (8, 64):
        emit(sequence_trial(4096, weight_count))
    print("# fixed weights, changing eligibility")
    print("rows\tselection\tmean_eligible\tk\tgroups\tgroup_setup_us"
          "\tscan_us\theap_us\tplanes_us\tgroups_us\tbest_over_groups")
    for n in sizes:
        for sparse in (False, True):
            emit(filter_trial(n, 8, sparse))
    print("# unordered selected mask, boundary score, above and tie masks")
    print("rows\tweights\tk\tgroups\tindexed_setup_us\tgroup_scan_us"
          "\tplanes_us\tindexed_us\tscan_over_planes\tscan_over_indexed")
    for n in (256, 1024):
        for wide in (False, True):
            emit(cut_trial(n, wide))
    print("# one-shot, all eligible")
    print("rows\tk\ttranspose_us\tlut_us\tpop_us\tplanes_cold_us\tfixed_cold_us")
    for n in sizes:
        emit(cold_trial(n))
