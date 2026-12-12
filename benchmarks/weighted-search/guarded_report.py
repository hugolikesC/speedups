"""Score an exact fallback guarantee on the previously opened search fixture."""
from fractions import Fraction as F
from pathlib import Path
import sys

from fixture import load
from report import completions, ensure

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "labs/ranked_search/weighted"))
from guarded import protect

CAPS = (F(1), F(101, 100), F(21, 20), F(11, 10), F(5, 4), F(3, 2), F(2), F(5), F(8))


def evaluate(data, name, cap):
    p, orders = data["costs"], data["orders"]
    n = len(p)
    queries = data["queries"]
    fav = orders[name]
    solo = [fav] + [v for k, v in orders.items() if k != name]
    plan = protect(p, solo, cap)
    lottery = plan.lottery
    det = completions(p, plan.order)
    ensure(tuple(completions(p, fav)) == plan.favorite, "favorite costs")
    mass = F()
    expected = [F()] * n
    total = sum(p)

    def work(values):
        return [min((values[i] for i in q["hits"]), default=total) for q in queries]

    fair = [F()] * len(queries)
    for weight, order in lottery.support():
        mass += weight
        c = completions(p, order)
        for i, t in enumerate(c):
            expected[i] += weight * t
        for i, t in enumerate(work(c)):
            fair[i] += weight * t
    ensure(mass == 1 and tuple(expected) == lottery.expected, "lottery expectation")
    for actual, ratio in ((det, plan.deterministic), (expected, lottery.ratio)):
        ensure(max(F(x, y) for x, y in zip(actual, plan.best)) == ratio, "best factor")
        ensure(max(F(x, y) for x, y in zip(actual, plan.favorite)) <= cap, "favorite cap")
    for values, ratio in ((work(det), plan.deterministic), (fair, lottery.ratio)):
        ensure(all(t <= cap*f and t <= ratio*d for t,f,d in
                   zip(values, work(plan.favorite), work(plan.best))), "multi-hit bound")
    return (plan.deterministic, lottery.ratio, sum(work(det)), sum(fair), plan.passes)


def main():
    data = load()
    print("""# How much does protecting a favorite cost?

[Algorithm](../../labs/ranked_search/weighted/GUARDED.md) · [Original experiment](RESULTS.md)

This exploratory comparison uses the same 32 queries after opening the data. The second favorite was chosen because it minimized the earlier total. Each cap limits the work relative to the favorite on any fixed input. The two factors compare work with the best of all eight supplied orders on each input. They apply even to matches absent from this workload.

The deterministic column bounds actual work. The lottery bounds expected work. Individual draws can exceed either limit. Totals charge whole files in bytes. They include all six misses. The solver uses no hit data. Passes counts scans to find the optimal expected factor. Displayed factors are rounded, with all comparisons performed on exact rationals.""")
    for name in ("natural", "small_first"):
        print(f"\n## Favorite order `{name}`\n")
        print("| Cap | Deterministic factor | Expected factor | Deterministic bytes | Expected bytes | Passes |")
        print("|---:|---:|---:|---:|---:|---:|")
        previous = None
        for cap in CAPS:
            d, r, td, tr, passes = evaluate(data, name, cap)
            if previous:
                ensure(d <= previous[0] and r <= previous[1], "nonmonotone guarantee")
            previous = d, r
            print(f"| {float(cap):.2f} | {float(d):.6f} | {float(r):.6f} | "
                  f"{td:,} | {float(tr):,.1f} | {passes} |")


if __name__ == "__main__":
    main()
