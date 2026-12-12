"""Fold redundant weight planes before batch filtering. Python 3.10+."""
from argparse import ArgumentParser
from collections import defaultdict
from copy import copy
from functools import reduce
from math import gcd
from operator import and_, itemgetter, or_
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from .cohorts import Numbers
    from .native.bitgroups import Panel
else:
    from cohorts import Numbers
    from native.bitgroups import Panel


def compact(panel):
    """Return a shallow panel copy with an exact, nonnegative weight expansion."""
    out = copy(panel)
    full = panel.groups[0]
    scales = defaultdict(int)
    for mask, scale in panel.variable:
        # Canonicalize a mask and its complement by making row zero absent.
        if mask & 1:
            out.constant += scale
            mask, scale = full ^ mask, -scale
        scales[mask] += scale
    terms = []
    for mask, scale in scales.items():
        if scale < 0:
            out.constant += scale
            mask, scale = full ^ mask, -scale
        if scale:
            terms.append((mask, scale))
    out.variable = tuple(terms)

    # For at most eight price classes, try the minimum price plus premiums.
    # Abort as soon as class masks cannot use fewer terms.
    if len(terms) < 2:
        return out
    cells = [(full, out.constant)]
    for mask, scale in terms:
        split = []
        for group, price in cells:
            hit = group & mask
            if hit:
                split.append((hit, price + scale))
            if hit != group:
                split.append((group ^ hit, price))
        if len(split) > min(8, len(terms)):
            return out
        cells = split
    out.constant = min(price for _, price in cells)
    out.variable = tuple((m, price - out.constant) for m, price in cells if price > out.constant)
    return out


def prepare(rows, *, fold=False):
    """Build a panel for (16 flag bits, 2 group bits, nonnegative amount)."""
    def bits(values, width=None):
        col = Numbers.from_values(values)
        if col.origin < 0 or col.known.bit_count() != len(rows):
            raise ValueError("expected complete nonnegative values")
        if width is None:
            return col.planes
        if len(col.planes) > width:
            raise ValueError("field exceeds its bit width")
        return col.planes + (0,) * (width - len(col.planes))
    amounts = list(map(itemgetter(2), rows))
    unit = 1
    # The sample can only veto a search. Confirm any divisor on the entire column.
    sample = amounts[:64] if fold else ()
    many = len(set(sample)) > 8
    if many and gcd(*sample) > 1:
        step = gcd(*amounts)
        # Every bit that varies in the sample needs a plane in the original panel.
        varying = (reduce(or_, sample) ^ reduce(and_, sample)).bit_count()
        if step > 1 and (max(amounts) // step).bit_length() < varying:
            unit = step
            amounts = [x // unit if type(x) is int else x for x in amounts]
    p = Panel(len(rows), bits(map(itemgetter(0), rows), 16),
              groups=bits(map(itemgetter(1), rows), 2), weight_planes=bits(amounts))
    if unit > 1:
        p.constant *= unit
        p.variable = tuple((m, f * unit) for m, f in p.variable)
    # Different prefixes rule out equal or complementary planes in the full panel.
    if many:
        prefix = (1 << len(sample)) - 1
        keys = {(m & prefix) ^ (prefix if m & 1 else 0) for m, _ in p.variable}
        if len(keys) == len(p.variable):
            return p
    return compact(p) if fold else p


def oracle(rows, filters):
    """Inspect original rows. Neither packing nor the plane identities are used."""
    answers = []
    for need, omit in filters:
        yes = sum(1 << i for i in set(need))
        no = sum(1 << i for i in set(omit))
        if yes & no:
            answers.append((0,) * 6)
            continue
        test = yes | no
        n = w = n1 = w1 = n2 = w2 = 0
        for flags, groups, amount in rows:
            if flags & test != yes:
                continue
            n += 1
            w += amount
            if groups & 1:
                n1 += 1
                w1 += amount
            if groups & 2:
                n2 += 1
                w2 += amount
        answers.append((n, w, n1, w1, n2, w2))
    return answers


def queries(rng, count=48):
    batch = []
    for i in range(count):
        a, b, c = rng.sample(range(12), 3)
        region = [12 + rng.randrange(4)] if i % 2 else []
        batch.append(([a] + region, (b, c)[:i % 3]))
    return batch


def check(library):
    rng = Random(8391)
    tests = queries(rng) + [([], []), ([1], [1]), ([3, 3], []), ([], [8, 8])]
    for n in (0, 1, 7, 63, 64, 65, 131):
        for prices in ((0,), (17,), (1, 16), (8, 9, 121), tuple(257*i for i in range(16)),
                       tuple(10_000*i for i in range(29))):
            rows = [(rng.getrandbits(16), rng.randrange(4), rng.choice(prices)) for _ in range(n)]
            raw = prepare(rows)
            smaller = prepare(rows, fold=True)
            expected = oracle(rows, tests)
            if len(smaller.variable) > len(raw.variable):
                raise AssertionError("extra masks")
            if raw.python(tests) != expected or smaller.python(tests) != expected:
                raise AssertionError((n, prices))
            if library and smaller.native(library).run(tests) != expected:
                raise AssertionError(("native", n, prices))

    # A suffix can break a common unit suggested by the first 64 amounts.
    late = [(i, i % 4, 10_000*i) for i in range(64)] + [(3, 3, 5_000_001)]
    if prepare(late, fold=True).python(tests) != oracle(late, tests):
        raise AssertionError("late off-grid value")

    # Dividing by three blindly would turn six variable masks into seven.
    sparse = [(0, 0, x) for x in range(0, 400, 3) if x % 128 < 16]
    limited = prepare(sparse, fold=True)
    if len(limited.variable) > 6 or limited.python(tests) != oracle(sparse, tests):
        raise AssertionError("sparse binary prices")

    # Exhaust every selection of a tiny book, including large common offsets.
    filters = [([i], []) for i in range(128)]
    for offset in (0, 1 << 180):
        weights = [offset + w for w in (0, 11, 11, 3, 0, 3, 1)]
        p = Panel(7, range(128), filters, weight_planes=Numbers.from_values(weights).planes)
        expected = [(i.bit_count(), sum(w for j, w in enumerate(weights) if (i >> j) & 1))
                    for i in range(128)]
        if compact(p).python() != expected or p.python() != expected:
            raise AssertionError("subset totals")


def trial(rows, first, second, label, library):
    if label == "direct":
        run = lambda batch: oracle(rows, batch)
        terms = 0
        ready = start = process_time_ns()
    else:
        start = process_time_ns()
        p = prepare(rows, fold=label.endswith("folded"))
        run = p.native(library).run if label.startswith("native") else p.python
        terms = len(p.variable)
        ready = process_time_ns()
    a = run(first)
    cold = process_time_ns()
    b = run(second)
    end = process_time_ns()
    return (a, b), terms, (ready-start, cold-start, end-cold)


def compare(name, rows, count, library):
    rng, shuffle = Random(17031), Random(104307)
    methods = ["direct", "python", "folded"]
    if library:
        methods.extend(["native", "native-folded"])
    samples = defaultdict(list)
    widths = {}
    order = methods.copy()
    repeats = 32 if len(rows) < 128 else 1
    for _ in range(5):
        batches = [(queries(rng, count), queries(rng, count)) for _ in range(repeats)]
        shuffle.shuffle(order)
        answers = {}
        for label in order:
            runs = [trial(rows, a, b, label, library) for a, b in batches]
            answers[label] = [answer for answer, _, _ in runs]
            widths[label] = runs[0][1]
            samples[label].append([sum(t) / repeats for t in zip(*(r[2] for r in runs))])
        for label in methods[1:]:
            if answers[label] != answers["direct"]:
                raise AssertionError((name, label))
    for label in methods:
        setup, cold, warm = (median(t)/1000 for t in zip(*samples[label]))
        print(f"{name:9} {len(rows):5} {count:3} {label:14} {widths[label]:5}"
              f" {setup:9.1f} {cold:9.1f} {warm:9.1f}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--native", help="optional path to your compiled bitgroups library")
    args = parser.parse_args()
    check(args.native)
    rng = Random(50983)
    prices = (5_990_000, 9_490_000, 19_990_000, 39_990_000)
    tiered, metered = [], []
    for _ in range(16387):
        flags = rng.getrandbits(12) | (1 << rng.randrange(12, 16))
        groups = rng.randrange(4)
        tiered.append((flags, groups, rng.choice(prices)))
        metered.append((flags, groups, rng.randrange(5_000_000, 40_000_000)))
    invoiced = [(f, g, (x // 10_000) * 10_000) for f, g, x in metered]
    print("Five shuffled rounds. Median process CPU microseconds.")
    print("case       rows   Q backend        terms     setup      cold      warm")
    compare("tiny", tiered[:48], 1, args.native)
    compare("single", tiered, 1, args.native)
    for count in (4, 8, 48):
        compare("tiered", tiered, count, args.native)
    compare("invoiced", invoiced, 48, args.native)
    compare("metered", metered, 48, args.native)
    print("All count and weight tuples agree with the row oracle.")


if __name__ == "__main__":
    main()
