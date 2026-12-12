"""Check worst-case fixed search orders on archived file sizes and illustrative cost intervals."""
import argparse
from fractions import Fraction as F
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def prefixes(order):
    seen = set()
    out = [None] * len(order)
    for i in order:
        seen.add(i)
        out[i] = frozenset(seen)
    return out


def work(prefix, cost):
    return sum(map(cost.__getitem__, prefix))


def tables(lo, orders):
    out = []
    for rival in orders:
        sets = prefixes(rival)
        out.append([(s, work(s, lo)) for s in sets])
    return out


def endpoint(prefix, bound, lo, hi):
    # Put all jobs in the rival prefix at low cost and all other jobs high.
    # For factors above one this is the worst possible common cost vector.
    base, denominator = bound
    numerator = work(prefix - base, hi) + denominator - work(base - prefix, lo)
    return F(numerator, denominator)


def independent(lo, hi, order, rivals):
    require(sorted(order) == list(range(len(lo))), "not a permutation")
    prior = prefixes(order)
    return tuple(max(F(1), max(endpoint(prior[i], bounds[i], lo, hi) for i in order))
                 for bounds in rivals)


def lower_bound(lo, hi, witness, rivals, caps):
    # Some job must finish last in the witness in every possible schedule.
    subset = frozenset(witness)
    require(subset and len(subset) == len(witness), "no critical subset")
    possible = []
    for i in subset:
        factors = [max(F(1), endpoint(subset, bounds[i], lo, hi)) for bounds in rivals]
        if all(c is None or t <= c for t, c in zip(factors, caps)):
            possible.append(max(factors))
    return min(possible) if possible else None


def shared_score(candidate, endpoints):
    # Evaluate sums over candidate sets directly, without the solver's scan.
    done = prefixes(candidate)
    traces = []
    for costs, rivals in endpoints:
        times = [work(s, costs) for s in done]
        traces.append(tuple(max(F(t, b[1]) for t, b in zip(times, bounds))
                            for bounds in rivals))
    return tuple(map(max, zip(*traces)))


def shared_bound(witness, endpoints, caps):
    subset = frozenset(witness)
    require(subset and len(subset) == len(witness), "no shared critical subset")
    lower = []
    for i in subset:
        times = []
        for costs, rivals in endpoints:
            elapsed = work(subset, costs)
            times.append([F(elapsed, bounds[i][1]) for bounds in rivals])
        factors = [max(1, *t) for t in zip(*times)]
        if all(c is None or t <= c for c, t in zip(caps, factors)):
            lower.append(max(factors))
    return min(lower) if lower else None


def dec(r):
    return f"{float(r):.5f}"


def row(*cells):
    print("| " + " | ".join(map(str, cells)) + " |")


def replay(queries, costs, order):
    cumulative = [0] * len(costs)
    t = 0
    for i in order:
        t += costs[i]
        cumulative[i] = t
    return sum(min((cumulative[i] for i in q["hits"]), default=t) for q in queries)


def main(repo):
    public = repo / "benchmarks/weighted-search"
    library = repo / "labs/ranked_search/weighted"
    sys.path[:0] = [str(public), str(library), str(library / "uncertain"),
                    str(library / "scenarios")]
    import box
    import scenarios
    import fixture
    from order_only import plan

    data = fixture.load()
    p = tuple(data["costs"])
    queries = data["queries"]
    order_names = ["natural", *[k for k in data["orders"] if k != "natural"]]
    orders = [tuple(data["orders"][k]) for k in order_names]
    require(len(orders) == 8 and len(queries) == 32 and len(p) == 338, "unexpected fixture")
    print("# Search guarantees with uncertain file costs")
    print()
    print("Natural is path order. Best is the cheapest of the eight supplied orders for each")
    print("query at the same realized costs. The old order uses exact byte sizes in planning.")
    print("The robust order uses both endpoints. Each has a separate worst factor against")
    print("Natural and against Best, evaluated across the specified box. Smaller is better.")
    print("The last two columns replay 32 known queries at the **low** endpoint only.")
    print("Those sums use bytes. They are descriptive and play no role in the optimization.")
    print()
    print("| High cost | Natural cap | Old / natural | Old / best | Robust / natural | Robust / best | Critical jobs | Old bytes | Robust bytes |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    joint = []
    for name, mult, add in [("p", 1, 0), ("2p", 2, 0), ("p + 256", 1, 256),
                            ("p + 4096", 1, 4096), ("p + 32768", 1, 32768)]:
        hi = tuple(mult*x+add for x in p)
        rival_sets = tables(p, orders)
        endpoints = ((p, rival_sets), (hi, tables(hi, orders)))
        for cap in (None, F(11, 10), F(2)):
            bounds = [cap] + [None] * (len(orders)-1)
            old, old_order = plan(p, orders, cap or max(sum(p), 1))
            ans = box.solve(p, hi, orders, bounds)
            require(isinstance(ans, box.Optimal), "favorite should be feasible")
            a = independent(p, hi, old_order, rival_sets)
            b = independent(p, hi, ans.order, rival_sets)
            require(a == box.evaluate(p, hi, orders, old_order), "old score")
            require(b == box.evaluate(p, hi, orders, ans.order), "new score")
            require((cap is None or b[0] <= cap) and max(b) == ans.ratio, "infeasible result")
            lower = lower_bound(p, hi, ans.witness, rival_sets, bounds)
            require(lower == ans.ratio, "not a matching certificate")
            if add == 0:
                effective = 1+(cap-1)/mult if cap is not None else sum(p)
                nominal = plan(p, orders, effective)[0]
                require(max(a) == 1+mult*(old-1) and max(b) == 1+mult*(nominal-1),
                        "uniform scaling identity")
            note = " (over cap)" if cap is not None and a[0] > cap else ""
            cells = [name, str(cap or "none"), dec(a[0])+note, dec(max(a)), dec(b[0]),
                     dec(max(b)), len(ans.witness), f"{replay(queries, p, old_order):,}",
                     f"{replay(queries, p, ans.order):,}"]
            row(*cells)

            shared = scenarios.solve((p, hi), orders, bounds)
            require(isinstance(shared, scenarios.Optimal), "favorite should be feasible")
            scores = []
            for candidate in (old_order, ans.order, shared.order):
                d = shared_score(candidate, endpoints)
                require(d == scenarios.evaluate((p, hi), orders, candidate), "shared scoring")
                scores.append(d)
            before, box_plan, after = scores
            require(cap is None or after[0] <= cap, "shared cap")
            require(shared.ratio == max(after) <= max(box_plan) <= max(b), "shared bounds")
            require(shared_bound(shared.witness, endpoints, bounds) == shared.ratio,
                    "shared optimality certificate")
            if add == 0:
                require(shared.ratio == old == max(before), "common scale cancellation")
            flag = " (over cap)" if cap is not None and before[0] > cap else ""
            joint.append((name, str(cap or "none"), dec(before[0]) + flag, dec(max(before)),
                          dec(max(box_plan)), dec(after[0]), dec(shared.ratio), len(shared.witness),
                          f"{replay(queries, p, shared.order):,}"))

    print()
    print("## When the same unknown affects every file")
    print()
    print("Here every row is scored on the line segment between the two cost vectors.")
    print("Box plan reuses the order from the first table, now facing only shared uncertainty.")
    print("Shared optimizes for exactly that smaller set. Each factor includes every query,")
    print("even though the final column counts only the 32 recorded queries at low cost.")
    print()
    row("High cost", "Natural cap", "Old / natural", "Old / best", "Box plan / best",
        "Shared / natural", "Shared / best", "Critical jobs", "Shared bytes")
    row("---", *(["---:"] * 8))
    for record in joint:
        row(*record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[2])
    main(parser.parse_args().repo.resolve())
