"""Reproducible local throughput comparisons. All methods return exact results.

A trial factory creates a callable. Cold trials include construction in
that callable. Warm trials do their one-time setup outside the timer and
always start from the same data. Every timed result is checked.
"""
import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import compress
from math import isqrt, lcm
import json
from operator import eq, getitem
import platform
from random import Random
from statistics import median
from time import perf_counter_ns, process_time_ns


def identity(value):
    return value


@dataclass
class Case:
    name: str
    count: int
    unit: str
    reference: Callable
    candidate: Callable
    observe: Callable = identity


def ready(function):
    """A pure, repeatable callable with no per-sample setup."""
    return lambda: function


def measure(case, repeat):
    expected = case.observe(case.reference()())
    if case.observe(case.candidate()()) != expected:
        raise AssertionError(f"{case.name}: warm-up mismatch")
    wall = [[], []]
    cpu = [[], []]
    for turn in range(repeat):
        for side in (turn % 2, 1 - turn % 2):
            work = (case.candidate if side else case.reference)()
            p0 = process_time_ns()
            t0 = perf_counter_ns()
            value = work()
            t1 = perf_counter_ns()
            p1 = process_time_ns()
            if case.observe(value) != expected:
                raise AssertionError(f"{case.name}: timed mismatch on side {side}")
            del value, work
            wall[side].append(max(1, t1 - t0))
            cpu[side].append(p1 - p0)
    a, b = map(median, wall)
    ca, cb = map(median, cpu)
    return dict(case=case.name, count=case.count, unit=case.unit,
                reference_ms=a / 1e6, candidate_ms=b / 1e6, speedup=a / b,
                reference_per_s=1e9 * case.count / a, candidate_per_s=1e9 * case.count / b,
                cpu_speedup=ca / cb if ca and cb else None, wall_ns=wall, cpu_ns=cpu)


def packed_cases(opt):
    from bitplanes import PackedScores, agreement_counts
    r = Random(opt.seed)
    n = opt.rows
    codes = bytes(i & 3 for i in range(256))
    def column():
        return r.randbytes(n).translate(codes)
    ref = column()
    data = {i: column() for i in range(4)}
    flags = {}
    for i in range(opt.groups):
        t = 32 + (i * 61) % 193
        flags[i] = r.randbytes(n).translate(bytes(int(j < t) for j in range(256)))
    cells = len(data) * len(flags)

    def plain():
        return {k: (sum(map(eq, ref, c)), n) for k, c in data.items()}

    def xor_counts():
        target = int.from_bytes(ref, "little")
        return {k: ((target ^ int.from_bytes(c, "little")).to_bytes(n, "little").count(0), n)
                for k, c in data.items()}

    def hot_codes():
        return agreement_counts(ref, data)

    yield Case("packed.one_pass", n * len(data), "pairs", ready(plain), ready(hot_codes))
    yield Case("packed.vs_xor", n * len(data), "pairs", ready(xor_counts), ready(hot_codes))

    # Stronger baseline for reused alignments: compute each equality once.
    hit = {k: bytes(map(eq, ref, c)) for k, c in data.items()}
    def compressed():
        out = {}
        for g, f in flags.items():
            size = f.count(1)
            out[g] = {k: (sum(compress(h, f)), size) for k, h in hit.items()}
        return out

    def byte_lanes():
        # Also offer an integer AND baseline, one low bit in each byte.
        target = int.from_bytes(ref, "little")
        is_zero = b"\x01" + bytes(255)
        masks = {}
        for k, c in data.items():
            raw = (target ^ int.from_bytes(c, "little")).to_bytes(n, "little")
            masks[k] = int.from_bytes(raw.translate(is_zero), "little")
        groups = {g: int.from_bytes(f, "little") for g, f in flags.items()}
        def report():
            out = {}
            for g, f in groups.items():
                size = f.bit_count()
                out[g] = {k: ((h & f).bit_count(), size) for k, h in masks.items()}
            return out
        return report

    def packed():
        index = PackedScores(ref, data)
        groups = {g: index.mask(f) for g, f in flags.items()}
        return lambda: index.report(groups)

    one = packed()
    yield Case("packed.group_cold", cells, "counts", ready(lambda: byte_lanes()()),
               ready(lambda: packed()()))
    yield Case("packed.group_reuse", cells, "counts", ready(compressed), ready(one))
    yield Case("packed.vs_byte_lanes", cells, "counts", ready(byte_lanes()), ready(one))


def _scores(support, matched, n):
    # A full scan of the live classes, sharing one denominator to avoid
    # constructing a separate Fraction for every label.
    terms = [(matched[key], size) for key, size in support.items() if size]
    scale = lcm(*(size for _, size in terms))
    num = sum(hits * (scale // size) for hits, size in terms)
    return Fraction(sum(matched.values()), n), Fraction(2 * num, scale * len(terms))


def _pair_counts(left, right):
    support = Counter(left)
    support.update(right)
    matched = Counter(compress(left, map(eq, left, right)))
    return support, matched


def incremental_cases(opt):
    from incremental import IncrementalScores
    r = Random(opt.seed + 1)
    n = opt.rows
    left = [r.randrange(opt.classes) for _ in range(n)]
    right = [x if r.randrange(4) else r.randrange(opt.classes) for x in left]
    edits = [(r.randrange(n), r.randrange(opt.classes), r.randrange(opt.classes)) for _ in range(opt.edits)]

    def full():
        return _scores(*_pair_counts(left, right), n)

    def build():
        return IncrementalScores.from_columns(left, right)

    def maintained():
        index = build()
        index.scores()
        def run():
            out = []
            for i, a, b in edits:
                index.update(i, a, b)
                out.append(index.scores())
            return out
        return run

    def recount():
        x, y = left.copy(), right.copy()
        def run():
            out = []
            for i, a, b in edits:
                x[i], y[i] = a, b
                out.append(_scores(*_pair_counts(x, y), n))
            return out
        return run

    def delta_counts():
        x, y = left.copy(), right.copy()
        support, matched = _pair_counts(x, y)
        def run():
            out = []
            for i, a, b in edits:
                c, d = x[i], y[i]
                support[c] -= 1
                support[d] -= 1
                if not support[c]:
                    del support[c]
                if c != d and not support[d]:
                    del support[d]
                support[a] += 1
                support[b] += 1
                if c == d:
                    matched[c] -= 1
                    if not matched[c]:
                        del matched[c]
                if a == b:
                    matched[a] += 1
                x[i], y[i] = a, b
                out.append(_scores(support, matched, n))
            return out
        return run

    yield Case("pairs.one_pass", n, "rows", ready(full), ready(lambda: build().scores()))
    yield Case("pairs.vs_recount", len(edits), "edits", recount, maintained)
    yield Case("pairs.vs_delta_counts", len(edits), "edits", delta_counts, maintained)


def rank_cases(opt):
    from ranks import Frontier, RankTable, Report, _histogram
    r = Random(opt.seed + 2)
    n, bins = opt.rows, opt.bins
    def row():
        s = r.randrange(bins)
        return s, r.randrange(bins + 1) <= s
    rows = [row() for _ in range(n)]
    copy = rows.copy()
    moves = []
    for _ in range(opt.edits):
        i = r.randrange(n)
        v = row()
        if v == copy[i]:
            v = (v[0], not v[1])
        moves.append((copy[i], v))
        copy[i] = v

    def histogram():
        y, z = [0] * bins, [0] * bins
        for s, flag in rows:
            (y if flag else z)[s] += 1
        return y, z

    def scan(y, z, lo=0, hi=bins):
        a = b = wins = gain = good = bad = 0
        cut = bins
        for i in range(hi - 1, lo - 1, -1):
            u, v = y[i], z[i]
            if u or v:
                wins += (2 * a + u) * v
                a += u
                b += v
                value = 2 * a - 3 * b
                if value >= gain:
                    gain, good, bad, cut = value, a, b, i
        return Report(a, b, wins, cut, good, bad, gain)

    def build():
        return RankTable(bins, rows, reward=2, penalty=3)

    def flat():
        y, z = histogram()
        def run():
            out = []
            for (i, f), (j, g) in moves:
                (y if f else z)[i] -= 1
                (y if g else z)[j] += 1
                out.append(scan(y, z))
            return out
        return run

    def blocks():
        # Stronger comparison: repair only the changed sqrt-sized blocks,
        # then sweep their summaries from high scores to low scores.
        width = isqrt(bins)
        y, z = histogram()
        def chunk(j):
            return scan(y, z, j * width, min((j + 1) * width, bins))
        packed = [chunk(i) for i in range((bins + width - 1) // width)]
        def merge():
            a = b = wins = gain = good = bad = 0
            cut = bins
            for h in reversed(packed):
                wins += h.twice_wins + 2 * a * h.negative
                value = 2 * a - 3 * b + h.utility
                if h.threshold < bins and value >= gain:
                    gain, cut = value, h.threshold
                    good, bad = a + h.accepted_positive, b + h.accepted_negative
                a += h.positive
                b += h.negative
            return Report(a, b, wins, cut, good, bad, gain)
        def run():
            out = []
            for (i, f), (j, g) in moves:
                (y if f else z)[i] -= 1
                (y if g else z)[j] += 1
                left, right = i // width, j // width
                packed[left] = chunk(left)
                if right != left:
                    packed[right] = chunk(right)
                out.append(merge())
            return out
        return run

    def tree():
        index = build()
        def run():
            out = []
            for a, b in moves:
                index.replace(a, b)
                out.append(index.report())
            return out
        return run

    yield Case("ranks.one_pass", n, "rows", ready(lambda: scan(*histogram())),
               ready(lambda: build().report()))
    yield Case("ranks.vs_histogram", len(moves), "edits", flat, tree)
    yield Case("ranks.vs_blocks", len(moves), "edits", blocks, tree)

    # Try many reward and penalty settings on one frozen snapshot. The
    # comparison already knows the cumulative counts at every distinct score.
    settings = [(r.randrange(1, 1000), r.randrange(1, 1000)) for _ in moves]
    def cumulative(validate=False):
        y, z = _histogram(bins, rows) if validate else histogram()
        cuts = [(bins, 0, 0)]
        a = b = 0
        for i in range(bins - 1, -1, -1):
            if y[i] or z[i]:
                a += y[i]
                b += z[i]
                cuts.append((i, a, b))
        return cuts

    def cost_scan(cuts):
        result = []
        for reward, penalty in settings:
            best = 0
            winner = cuts[0]
            for point in cuts:
                gain = reward * point[1] - penalty * point[2]
                if gain >= best:
                    winner, best = point, gain
            result.append(winner)
        return result

    def cost_hull(hull):
        return hull.best_many(settings)

    def monotone(cuts):
        # The rightmost winner never moves left as reward/penalty
        # increases. Divide the sorted queries at their middle winner.
        # Scaling by the square of the maximum denominator sorts exactly.
        scale = max(p for _, p in settings)**2
        order = sorted(range(len(settings)), key=lambda j:
                       settings[j][0] * scale // settings[j][1])
        out = [None] * len(order)

        def solve(first, stop, lo, hi):
            if first == stop:
                return
            mid = (first + stop) // 2
            reward, penalty = settings[order[mid]]
            winner = lo
            best = reward * cuts[lo][1] - penalty * cuts[lo][2]
            for i in range(lo + 1, hi + 1):
                _, a, b = cuts[i]
                gain = reward * a - penalty * b
                if gain >= best:
                    best, winner = gain, i
            out[order[mid]] = cuts[winner]
            solve(first, mid, lo, winner)
            solve(mid + 1, stop, winner, hi)
        solve(0, len(order), 0, len(cuts) - 1)
        return out

    def make_hull():
        return Frontier.from_rows(bins, rows)

    def inspect(index):
        # Compare setup by querying the completed structures outside timing.
        return cost_hull(index) if isinstance(index, Frontier) else monotone(index)

    cuts = cumulative()
    hull = make_hull()
    vertices = hull.vertices
    slopes = [(d-b, c-a) for (_, a, b), (_, c, d) in zip(vertices, vertices[1:])]

    def rational_search():
        # The reference also has the complete hull and cached edge slopes.
        out = []
        for r, p in settings:
            left, right = 0, len(slopes)
            while left < right:
                mid = (left + right) // 2
                x, y = slopes[mid]
                if r * y >= p * x:
                    left = mid + 1
                else:
                    right = mid
            out.append(vertices[left])
        return out

    # A sorted batch admits a linear sweep over the precomputed slopes.
    def sort_key(values):
        scale = max(b for _, b in values)**2
        return lambda j: values[j][0] * scale // values[j][1]

    def sweep():
        result = [None] * len(settings)
        i = 0
        for j in sorted(range(len(settings)), key=sort_key(settings)):
            r, p = settings[j]
            while i < len(slopes) and r * slopes[i][1] >= p * slopes[i][0]:
                i += 1
            result[j] = vertices[i]
        return result

    ordered = [settings[j] for j in sorted(range(len(settings)), key=sort_key(settings))]
    def presorted():
        out = []
        i = 0
        for r, p in ordered:
            while i < len(slopes) and r * slopes[i][1] >= p * slopes[i][0]:
                i += 1
            out.append(vertices[i])
        return out

    cold = ready(lambda: cost_hull(make_hull()))
    warm = ready(lambda: cost_hull(hull))
    q = len(settings)
    yield Case("ranks.grid_setup", n, "rows", ready(cumulative), ready(make_hull), inspect)
    yield Case("ranks.grid_cold", q, "cuts", ready(lambda: cost_scan(cumulative())), cold)
    yield Case("ranks.monotone_cold", q, "cuts", ready(lambda: monotone(cumulative())), cold)
    yield Case("ranks.checked_cold", q, "cuts", ready(lambda: monotone(cumulative(True))), cold)
    yield Case("ranks.cost_grid", q, "cuts", ready(lambda: cost_scan(cuts)), warm)
    yield Case("ranks.vs_monotone", q, "cuts", ready(lambda: monotone(cuts)), warm)
    yield Case("ranks.vs_hull", q, "cuts", ready(rational_search), warm)
    yield Case("ranks.vs_sweep", q, "cuts", ready(sweep), warm)
    yield Case("ranks.presorted", q, "cuts", ready(presorted),
               ready(lambda: hull.best_many(ordered)))

    ratios = [Fraction(u, v) for u, v in settings]
    def f_scan():
        result = []
        total = cuts[-1][1]
        for beta2 in ratios:
            u, v = beta2.numerator, beta2.denominator
            offset = u * total
            good, den, winner = 0, 1, cuts[0]
            for point in cuts:
                _, a, b = point
                d = offset + v * (a + b)
                if a * den >= good * d:
                    good, den, winner = a, d, point
            result.append((winner, Fraction((u+v)*good, den) if total else Fraction(0)))
        return result
    yield Case("ranks.f_grid", len(settings), "cuts", ready(f_scan),
               ready(lambda: [hull.best_f(q) for q in ratios]))


def text_cases(opt):
    from textscore import TextScorer, score_answer
    r = Random(opt.seed + 3)
    # Catalog records have aliases, changes of case, and occasional edits.
    catalog = [(f"North {j} green glass", f"North {j} recycled glass")
               for j in range(96)]
    keys = [r.choice(catalog) for _ in range(opt.rows)]
    values = [r.choice((k[0].upper(), k[1], k[0].replace("green", "blue"),
                        "glass " + k[0], "")) for k in keys]

    def plain():
        return [score_answer(v, k) for v, k in zip(values, keys)]

    def build():
        return TextScorer(keys, cache_size=1024)

    def cold():
        return build().score_many(values)

    pre = build()
    def warm():
        return pre.score_many(values)

    def scalar_cache():
        memo = lru_cache(maxsize=1024)(score_answer)
        return list(map(memo, values, keys))

    # Give the lookup reference every required raw pair in advance, plus
    # one pre-aligned dictionary pointer per row. No misses or evictions.
    bank = {}
    for v, k in set(zip(values, keys)):
        bank.setdefault(k, {})[v] = score_answer(v, k)
    aligned = list(map(bank.__getitem__, keys))
    def lookup():
        return list(map(getitem, aligned, values))

    yield Case("text.cold", len(keys), "rows", ready(plain), ready(cold))
    yield Case("text.vs_cold_memo", len(keys), "rows", ready(scalar_cache), ready(cold))
    yield Case("text.vs_scalar", len(keys), "rows", ready(plain), ready(warm))
    yield Case("text.vs_pair_lookup", len(keys), "rows", ready(lookup), ready(warm))

    # The opposite extreme. Every pair is distinct, with caching disabled.
    size = min(opt.rows, 8192)
    unique = [f"Rack {i} level {i % 16}" for i in range(size)]
    changed = [f"Rack {i} level {i % 16 + 1}" for i in range(size)]
    once = TextScorer(unique, cache_size=0)
    yield Case("text.distinct", size, "rows",
               ready(lambda: [score_answer(v, k) for v, k in zip(changed, unique)]),
               ready(lambda: once.score_many(changed)))


SUITES = {"packed": packed_cases, "pairs": incremental_cases, "ranks": rank_cases,
          "text": text_cases}


def arguments(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", "--size", type=int, default=16384)
    p.add_argument("--bins", type=int, default=2048)
    p.add_argument("--groups", type=int, default=12)
    p.add_argument("--edits", type=int, default=24)
    p.add_argument("--classes", type=int, default=32, help="alphabet for the paired edits")
    p.add_argument("--repeat", "--repeats", type=int, default=3)
    p.add_argument("--seed", type=int, default=867)
    p.add_argument("--only", choices=SUITES)
    p.add_argument("--quick", action="store_true", help="small correctness and timing run")
    p.add_argument("--json", action="store_true", help="emit JSON including all raw timing samples")
    opt = p.parse_args(argv)
    if opt.quick:
        opt.rows, opt.bins, opt.groups, opt.edits, opt.repeat = 1000, 128, 4, 6, 1
    if min(opt.rows, opt.bins, opt.groups, opt.edits, opt.repeat, opt.classes) < 1:
        p.error("sizes, edits and repeat must be positive")
    return opt


def cases(opt):
    for name, suite in SUITES.items():
        if not opt.only or name == opt.only:
            yield from suite(opt)


def main(argv=None):
    opt = arguments(argv)
    env = dict(python=platform.python_version(), runtime=platform.python_implementation(),
               os=platform.system(), arch=platform.machine())
    results = [measure(case, opt.repeat) for case in cases(opt)]
    if opt.json:
        print(json.dumps(dict(environment=env, options=vars(opt), results=results), indent=2))
        return
    print(*env.values(), "seed", opt.seed, "rows", opt.rows, "bins", opt.bins,
          "groups", opt.groups, "edits", opt.edits, "classes", opt.classes, "repeats", opt.repeat)
    print("All results agreed. Median wall times in milliseconds. Ratios above 1 favor the index.")
    print(f"{'case':24} {'ref ms':>9} {'index ms':>9} {'wall x':>8} {'CPU x':>8}"
          f" {'ref/s':>12} {'index/s':>12}  unit")
    for x in results:
        cpu = f"{x['cpu_speedup']:.2f}" if x["cpu_speedup"] is not None else "n/a"
        print(f"{x['case']:24} {x['reference_ms']:9.3f} {x['candidate_ms']:9.3f}"
              f" {x['speedup']:8.2f} {cpu:>8}"
              f" {x['reference_per_s']:12,.0f} {x['candidate_per_s']:12,.0f}  {x['unit']}")


if __name__ == "__main__":
    main()
