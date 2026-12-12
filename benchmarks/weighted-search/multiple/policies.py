"""Recheck two simultaneous search limits against the archived fixture."""

from fractions import Fraction as F
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "labs/ranked_search/weighted/multicap"))
from fixture import declaration, load
from many import Infeasible, protect


def ensure(ok, reason):
    if not ok:
        raise ValueError(reason)


def completions(p, order):
    ensure(sorted(order) == list(range(len(p))), "invalid permutation")
    out = [0]*len(p)
    work = 0
    for i in order:
        work += p[i]
        out[i] = work
    return out


def area(p, ids):
    return (sum(p[i] for i in ids)**2 + sum(p[i]**2 for i in ids))//2


def equal_caps(p, natural, small):
    """Exact sharp common caps and a witnessing prefix for each."""
    d = list(map(min, natural, small))
    work = g = divisor = 0
    fixed = expected = (F(), 0, 0, 1)
    for length, i in enumerate(sorted(range(len(p)), key=d.__getitem__), 1):
        work += p[i]
        g += p[i]*work
        divisor += p[i]*d[i]
        fixed = max(fixed, (F(work, d[i]), length, work, d[i]))
        expected = max(expected, (F(g, divisor), length, g, divisor))
    return fixed, expected


def obstruction(p, limits, result, expected):
    ids = result.prefix
    ensure(len(set(ids)) == len(ids) and all(0 <= i < len(p) for i in ids), "certificate IDs")
    if expected:
        required, allowed = area(p, ids), sum(p[i]*limits[i] for i in ids)
    else:
        required, allowed = sum(p[i] for i in ids), max(limits[i] for i in ids)
    ensure(required == result.required > result.allowed == allowed, "invalid obstruction")


def score(plan, best, limits, queries):
    """Verify both optima and score the complete supports with integer masses."""
    p = plan.costs
    total = sum(p)
    ensure(tuple(best) == plan.best and tuple(limits) == plan.limits, "effective bounds")

    def work(c):
        return [min((c[i] for i in q["hits"]), default=total) for q in queries]

    query_best, query_limits = work(best), work(limits)

    def verify(model, singletons, outcomes, mass):
        ensure(max(F(c, mass*d) for c, d in zip(singletons, best)) == model.ratio,
               "best singleton factor")
        ensure(all(c <= mass*cap for c, cap in zip(singletons, limits)), "singleton cap")
        ensure(all(c <= mass*min(cap, model.ratio*d)
                   for c, d, cap in zip(outcomes, query_best, query_limits)), "query cap")

    fixed, lot = plan.fixed, plan.lottery
    deterministic = expected = None
    if isinstance(fixed, Infeasible):
        obstruction(p, limits, fixed, False)
    else:
        c = completions(p, fixed.order)
        values = work(c)
        verify(fixed, c, values, 1)
        # A permutation's achieved ratio has denominator <= total. Test a
        # rational just below the claimed optimum but above any smaller one.
        below = fixed.ratio - F(1, 2*total*fixed.ratio.denominator)
        due = [min(limit, below*v) for limit, v in zip(limits, best)]
        first = completions(p, sorted(range(len(p)), key=due.__getitem__))
        ensure(any(x > y for x, y in zip(first, due)), "fixed lower bound")
        deterministic = fixed.ratio, sum(values)

    if isinstance(lot, Infeasible):
        obstruction(p, limits, lot, True)
    else:
        ids = lot.witness
        ensure(len(set(ids)) == len(ids) and all(0 <= i < len(p) for i in ids), "witness IDs")
        ensure(any(lot.ratio*best[i] <= limits[i] for i in ids), "inactive comparison")
        ensure(area(p, ids) == sum(p[i]*min(limits[i], lot.ratio*best[i]) for i in ids),
               "expected lower bound")
        denominator = 2*lot.scale
        count = mass = 0
        singletons, outcomes = [0]*len(p), [0]*len(queries)
        for probability, order in lot.support():
            tickets = probability*denominator
            ensure(tickets.denominator == 1 and tickets > 0, "invalid mass")
            tickets = tickets.numerator
            mass += tickets
            count += 1
            c = completions(p, order)
            for i, x in enumerate(c):
                singletons[i] += tickets*x
            for i, x in enumerate(work(c)):
                outcomes[i] += tickets*x
        ensure(mass == denominator and count <= len(p), "support mass or size")
        ensure(tuple(F(t, mass) for t in singletons) == lot.expected, "incorrect means")
        verify(lot, singletons, outcomes, mass)
        expected = lot.ratio, F(sum(outcomes), mass)
    return deterministic, expected


def plan_for(data, natural_cap, small_cap):
    """Compete against all eight orders. Only the two named caps are active."""
    caps = {"natural": natural_cap, "small_first": small_cap}
    orders = data["orders"]
    return protect(data["costs"], orders.values(), [caps.get(k) for k in orders])


def tenths(value):
    units = round(10*value)
    return f"{units//10:,}.{units%10}"


def main():
    data, spec = load(), declaration()
    p, orders, queries = data["costs"], data["orders"], data["queries"]
    ensure(data["commit"] == spec["commit"], "fixture revision")
    ensure((len(p), sum(p), len(orders), len(queries), sum(not q["hits"] for q in queries))
           == (338, 2509154, 8, 32, 6), "fixture counts")
    size = sum(p)
    solo = {k: completions(p, v) for k, v in orders.items()}
    natural, small = solo["natural"], solo["small_first"]
    best = list(map(min, zip(*solo.values())))
    det, exp = equal_caps(p, natural, small)
    D, E = det[0], exp[0]
    pair = protect(p, [orders["natural"], orders["small_first"]])
    ensure((pair.fixed.ratio, pair.lottery.ratio) == (D, E), "common caps")

    # Optimize against small-first alone with a fixed path-order limit.
    path = F(11, 10)
    allowed = [min(size, path*t) for t in natural]
    guard = protect(p, [orders["small_first"]], limits=allowed)
    df, ef = score(guard, small, allowed, [])
    print("# Simultaneous limits on two search orders\n")
    print("[Model and derivation](README.md) · [Archived hits](../fixture.json)\n")
    print("| Minimum common cap | Prefix files | Prefix ratio | Reduced | Approximate |")
    print("|---|---:|---:|---:|---:|")
    for name, (ratio, k, a, b) in [("Fixed", det), ("Expected", exp)]:
        print(f"| {name} | {k} | {a}/{b} | {ratio} | {float(ratio):.9f} |")
    print(f"\nWith a natural cap of 1.10, the smallest possible small-first cap is "
          f"{df[0]} (about {float(df[0]):.6f}) for a fixed order and "
          f"{ef[0]} (about {float(ef[0]):.6f}) in expectation.\n")

    print("## If the eight-order factor has a budget\n")
    print("These are the smallest possible common caps on natural and small-first at each "
          "specified maximum factor versus the cheapest of all eight.\n")
    print("| Eight-order budget | Minimum fixed cap | Minimum expected cap |")
    print("|---:|---:|---:|")
    free = plan_for(data, None, None)
    two = list(map(min, natural, small))
    for budget in [free.lottery.ratio, free.fixed.ratio, 8, 10, 15, 25]:
        allowed = [min(size, budget*d) for d in best]
        inverse = protect(p, [orders["natural"], orders["small_first"]], limits=allowed)
        f, e = score(inverse, two, allowed, [])
        print(f"| {budget} | {f[0] if f else 'infeasible'} | {e[0] if e else 'infeasible'} |")

    def total(c):
        return sum(min((c[i] for i in q["hits"]), default=size) for q in queries)

    print("\n## If the two order caps are specified\n")

    print(f"Across the 32 archived queries, natural costs {total(natural):,} bytes, "
          f"small-first {total(small):,} and the cheapest of eight per query {total(best):,}. "
          "Both optimized factors below compare against all eight on every possible hit set. "
          "D and E stand for the exact common caps above. A dash leaves an order unprotected. "
          "Totals include six misses. Expected totals are rounded to a tenth of a byte.\n")
    print("| Natural cap | Small-first cap | Fixed factor | Expected factor | Fixed bytes | Expected bytes |")
    print("|---:|---:|---:|---:|---:|---:|")

    def label(x):
        return {None: "–", D: "D", E: "E"}.get(x, str(x))

    policies = [(v, v) for v in [None, path, F(9, 5), E, F(19, 10), D, 2, F(5, 2), 3, 6]]
    policies += [(path, None), (None, path), (path, 10), (path, 11), (F(3, 2), 3), (3, F(3, 2))]
    for a, b in policies:
        plan = plan_for(data, a, b)
        limits = [min(size, a*x if a else size, b*y if b else size)
                  for x, y in zip(natural, small)]
        fixed, lottery = score(plan, best, limits, queries)
        if a is None and b is None:
            pure = sorted(range(len(p)), key=best.__getitem__)
            clipped = sorted(pure, key=lambda i: (min(size, fixed[0]*best[i]), i))
            ensure(tuple(clipped) == plan.fixed.order, "unexpected deterministic tie break")
            ensure(total(completions(p, pure)) == 24500089, "original order total")
        if a == b and a is not None:
            ensure((fixed is not None) == (a >= D) and (lottery is not None) == (a >= E),
                   "equal-cap feasibility")
        if a == path and b is not None:
            ensure((fixed is not None) == (b >= df[0]) and (lottery is not None) == (b >= ef[0]),
                   "unequal-cap feasibility")
        f = str(fixed[0]) if fixed else "infeasible"
        e = str(lottery[0]) if lottery else "infeasible"
        x = f"{fixed[1]:,}" if fixed else "–"
        y = tenths(lottery[1]) if lottery else "–"
        print(f"| {label(a)} | {label(b)} | {f} | {e} | {x} | {y} |")


if __name__ == "__main__":
    main()
