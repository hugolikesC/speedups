"""Exact grouped sums using repeated label or reading boundaries.

Run in this directory with python3 -B challenge.py. Standard library only.
"""
from collections import defaultdict
from itertools import accumulate
from math import gcd, lcm
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from . import compact, grouped, indexed, periodic, phase
else:
    import compact, grouped, indexed, periodic, phase


def fold(n, p, scores):
    """Add n cyclic scores to slots 0, ..., p-1, returning visited slots."""
    q = len(scores)
    if n <= p:
        return [scores[i % q] for i in range(n)]
    if n <= q:
        return [sum(scores[i:n:p]) for i in range(p)]
    if p == 1:
        turns, tail = divmod(n, q)
        return [turns*sum(scores) + sum(scores[:tail])]

    # Each slot takes count scores a step of p apart, plus at most one
    # more. Slide the sum along the gcd(p,q) disjoint circles of scores.
    count, extra = divmod(n, p)
    g = gcd(p, q)
    turns, tail = divmod(count, q//g)
    windows = [0]*q
    for start in range(g):
        running = turns*sum(scores[start::g]) if turns else 0
        end = start
        for _ in range(tail):
            running += scores[end]
            end = (end+p) % q
        left = start
        for _ in range(q//g):
            windows[left] = running
            running += scores[end]-scores[left]
            left, end = (left+p) % q, (end+p) % q

    out = [windows[i % q] for i in range(p)]
    offset = (count*p) % q
    for i in range(extra):
        out[i] += scores[(offset+i) % q]
    return out


def project(n, a, p, b, readings, phases):
    """Combine reading blocks starting at equal offsets in the label cycle."""
    whole, rem = divmod(n, b)
    weights = fold(whole, phases, readings)
    delta, partial = [0]*p, [0]*p

    def prefix(pos, weight):
        # Add a weighted prefix to all label slots. Complete rounds go to
        # the initial running total, then a range update and one fragment.
        turns, pos = divmod(pos, a*p)
        slot, size = divmod(pos, a)
        delta[0] += turns*weight + weight
        delta[slot] -= weight
        partial[slot] += size*weight

    # Neighboring blocks share a boundary. Combine their two updates.
    previous = 0
    for i, x in enumerate(weights):
        prefix(i*b, previous-x)
        previous = x
    prefix(len(weights)*b, previous)
    if rem:
        x = readings[whole % len(readings)]
        start = (whole % phases)*b
        prefix(start, -x)
        prefix(start+rem, x)
    return [a*x+y for x, y in zip(accumulate(delta), partial)]


def orbit(n, a, labels, b, readings):
    """Group rows with label width a and integer reading width b."""
    periodic._validate(n, a, labels, b, readings)
    p, q = len(labels), len(readings)
    blocks, rem = divmod(n, a)
    period = b*q
    t = period // gcd(period, a)
    u = a*p // gcd(a*p, b)
    if a == b:
        amounts = [x*a for x in fold(blocks, p, readings)]
        last = rem*readings[blocks % q]
    elif u < t and u <= min(n//b, 65_536):
        # A complete rotation of reading starts covers every label.
        amounts = project(n, a, p, b, readings, u)
        rem = last = 0  # project already counts the partial final block
    elif t <= min(blocks, 65_536):
        sums = list(accumulate(readings, initial=0))

        def prefix(x):
            full, within = divmod(x, period)
            j, r = divmod(within, b)
            return b*(full*sums[-1] + sums[j]) + r*readings[j]

        scores, previous = [], 0
        for i in range(1, t+1):
            x = prefix(a*i)
            scores.append(x-previous)
            previous = x
        amounts = fold(blocks, p, scores)
        last = prefix(n)-prefix(n-rem) if rem else 0
    else:
        return periodic.sum_periodic(n, a, labels, b, readings)

    out = {}
    for key, amount in zip(labels, amounts):
        out[key] = out.get(key, 0) + amount
    if rem:
        key = labels[blocks % p]
        out[key] = out.get(key, 0) + last
    return out


def query(table, key, metric):
    """Select periodic and sparse paths on validated tables, with fallback."""
    if not table.n or type(key) is not str or type(metric) is not str:
        return grouped.sum_by(table, key, metric)
    k, v = table[key].spec, table[metric].spec
    if k[0] == 'p' and v[0] == 'p':
        return orbit(table.n, k[1], k[2:], v[1], v[2:])
    if k[0] != 'p' or v[0] != 'm':
        return grouped.sum_by(table, key, metric)

    # Sparse metrics contribute a baseline and one correction per exception.
    default = v[1] if len(v)//2-1 < table.n else 0
    width, labels = k[1], k[2:]
    p = len(labels)
    periodic._validate(table.n, width, labels, 1, [default, *v[3::2]])
    full, tail = divmod(table.n, p*width)
    out = {}
    for i, name in enumerate(labels):
        rows = full*width + min(width, max(0, tail-i*width))
        out[name] = out.get(name, 0) + rows*default
    for pos, x in zip(v[2::2], v[3::2]):
        out[labels[pos//width % p]] += x-default
    return out


def scan(rows, metric):
    out = defaultdict(int)
    for r in rows:
        out[r["zone"]] += r[metric]
    return dict(out)


def same(x, y):
    if list(x.items()) != list(y.items()) or any(type(v) is not int for v in x.values()):
        raise AssertionError("Aggregate mismatch")


def sliced(values, a, labels):
    # Strong control with the label schedule known and values already flat.
    out = defaultdict(int)
    step = a*len(labels)
    for j in range(min(len(values), step)):
        out[labels[j//a]] += sum(values[j::step])
    return dict(out)


def differential():
    rng = Random(32)
    for case in range(320):
        p, q = rng.randint(1, 17), rng.randint(1, 18)
        a, b = rng.randint(1, 7), rng.randint(1, 7)
        labels = tuple(rng.choice(("", "A", "A", "α", "e\u0301")) for _ in range(p))
        vals = tuple(rng.choice((0, 9, -13, -2**83, 2**94)) for _ in range(q))
        n = rng.randrange(1300)
        # Include huge counts with short exact joint periods.
        period = lcm(a*p, b*q)
        turns = 10**24 if case % 5 == 0 else 0
        out = defaultdict(int)
        for j in range(max(n, period if turns else 0)):
            weight = (turns if j < period else 0) + (j < n)
            out[labels[j//a % p]] += vals[j//b % q]*weight
        same(orbit(n+turns*period, a, labels, b, vals), out)
    # Repeated labels, variable density and partial last blocks.
    for _ in range(100):
        width, p = rng.randint(1, 8), rng.randint(1, 12)
        names = [rng.choice(("α", "z", "y", "z")) for _ in range(p)]
        n = rng.randint(width*(p-1)+1, 150)
        edits = sorted(rng.sample(range(n), rng.randrange(n+1)))
        changes = {i: rng.choice((0, -7, 2**91)) for i in edits}
        sparse = ["m", 2]
        for pair in changes.items():
            sparse.extend(pair)
        wire = [n, {"k": ["p", width, *names], "v": sparse}]
        target = defaultdict(int)
        for j in range(n):
            target[names[j//width % p]] += changes.get(j, 2)
        same(query(indexed.IndexedTable(indexed.frame(wire)), "k", "v"), target)
    # An unused default may have a non-integer type.
    for spec, want in [(["m", False, 0, 5, 1, -5, 2, 0], {"a": 0, "b": 0}),
                       (["m", 1, 1, -1], {"a": 0, "b": 1})]:
        t = indexed.IndexedTable(indexed.frame([3, {"k": ["p", 2, "a", "b"], "v": spec}]))
        same(query(t, "k", "v"), want)


def trials(cases, expected=None):
    # Warm each caller once, then shuffle complete method order per round.
    rng = Random(173)
    work = list(cases)
    samples = {k: [] for k in work}
    loops = {}
    for k in work:
        start = process_time_ns()
        result = cases[k]()
        duration = max(1, process_time_ns()-start)
        if expected is not None:
            same(result, expected)
        loops[k] = max(1, min(1024, 1_000_000 // duration))
    for _ in range(5):
        rng.shuffle(work)
        for k in work:
            fn, reps = cases[k], loops[k]
            start = process_time_ns()
            for _ in range(reps):
                fn()
            samples[k].append((process_time_ns()-start)/reps/1000)
    print("  ".join(f"{k} {median(v):.2f}" for k, v in samples.items()))


def materialized(n, sparse=False):
    rng = Random(481)
    a, p, b, q = 2, 113, 1, 127
    zones = tuple(f"bay-{rng.randrange(13):02d}" for _ in range(p))
    grams = tuple(rng.randrange(-33, 47) for _ in range(q))
    changes = {i: rng.randrange(-100, 100) for i in rng.sample(range(n), 19)}
    rows = [{"zone": zones[i//a % p], "grams": grams[i//b % q],
             "offset": changes.get(i, 1)} for i in range(n)]
    build = lambda: compact.pack(rows, "indexed")
    data = build()
    view = indexed.IndexedTable(data)
    print(f"\n{n} materialized rows, {len(data)} bytes, tags",
          *(view[k].tag for k in rows[0]))
    if (view["zone"].tag, view["grams"].tag, view["offset"].tag) != ("p", "p", "m"):
        raise AssertionError("Unexpected descriptors")
    for key in (("grams", "offset") if sparse else ("grams",)):
        wanted = scan(rows, key)
        flat = [r[key] for r in rows]
        old = lambda t: grouped.sum_by(t, "zone", key)
        new = lambda t: query(t, "zone", key)
        cases = {"scan": lambda: scan(rows, key),
                 "slices": lambda: sliced(flat, a, zones),
                 "fresh": lambda: old(indexed.IndexedTable(data)),
                 "new fresh": lambda: new(indexed.IndexedTable(data)),
                 "warm": lambda: old(view), "new warm": lambda: new(view)}
        if key == "grams":
            cases["stride"] = lambda: phase.phase(n, a, zones, b, grams)
            cases["orbit"] = lambda: orbit(n, a, zones, b, grams)
        print(key)
        trials(cases, wanted)
        if key == "grams" and sparse:
            trials({"build": build,
                    "build+old": lambda: old(indexed.IndexedTable(build())),
                    "build+new": lambda: new(indexed.IndexedTable(build()))})


def widths():
    # Fixed physical length. Vary only how long each reading lasts.
    rng = Random(19)
    n, a = 8193, 2
    labels = tuple(f"z{rng.randrange(11)}" for _ in range(37))
    readings = tuple(rng.randint(-100, 75) for _ in range(61))
    print(f"\n{n} rows, varying reading width, known schedules or flat column")
    for b in (1, 2, 4, 8, 16, 32, 64, 128):
        args = n, a, labels, b, readings
        flat = [readings[i//b % len(readings)] for i in range(n)]
        cases = {"slices": lambda: sliced(flat, a, labels),
                 "dispatch": lambda: periodic.sum_periodic(*args),
                 "stride": lambda: phase.phase(*args), "orbit": lambda: orbit(*args)}
        wanted = defaultdict(int)
        for i, amount in enumerate(flat):
            wanted[labels[i//a % len(labels)]] += amount
        print(f"b={b:3}  T={b*len(readings)//gcd(a,b*len(readings)):4}"
              f"  U={a*len(labels)//gcd(a*len(labels),b):2} ", end="")
        trials(cases, wanted)


def virtual():
    p, q = 257, 263
    labels = tuple(str(i % 71) for i in range(p))
    readings = tuple((i*37 % 413)-229 for i in range(q))
    cycles, cut = 10**12, p*q//2+17
    n = p*q*cycles+cut
    args = n, 1, labels, 1, readings
    # Each label slot visits each reading once per full coprime joint cycle.
    expected = defaultdict(int)
    for key in labels:
        expected[key] += cycles*sum(readings)
    for i in range(cut):
        expected[labels[i % p]] += readings[i % q]

    def folded_slices():
        # Only the small residual prefix is expanded in this control.
        prefix = (readings*((cut+q-1)//q))[:cut]
        sums = defaultdict(int)
        base = cycles*sum(readings)
        for name in labels:
            sums[name] += base
        for name, amount in sliced(prefix, 1, labels).items():
            sums[name] += amount
        return dict(sums)

    cases = {"dispatch": lambda: periodic.sum_periodic(*args),
             "slices": folded_slices,
             "stride": lambda: phase.phase(*args), "orbit": lambda: orbit(*args)}
    print(f"\nVirtual, {n} logical rows, {cut} residual rows")
    trials(cases, expected)


if __name__ == "__main__":
    differential()
    print("320 periodic and 102 sparse differential checks passed")
    print("Median CPU microseconds per call over 5 shuffled rounds")
    materialized(12289, sparse=True)
    materialized(457)
    widths()
    virtual()
