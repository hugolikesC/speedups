"""Recompute exact bytes, including every outcome of the lottery."""
from fractions import Fraction
from pathlib import Path
import sys

from baselines import evaluate
from fixture import load

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'labs/ranked_search/weighted'))
from weighted import solve


def ensure(ok, msg):
    if not ok:
        raise ValueError(msg)


def completions(costs, order):
    by_id = [0] * len(costs)
    total = 0
    for idx in order:
        total += costs[idx]
        by_id[idx] = total
    ensure(sorted(order) == list(range(len(costs))), "invalid permutation")
    return by_id


def measure(data):
    p = data["costs"]
    size = sum(p)
    solo = data["orders"]
    plan = solve(p, solo.values(), include_ascending=False)
    earliest = list(map(min, zip(*(completions(p, order) for order in solo.values()))))
    ensure(list(plan.deadlines) == earliest, "deadlines")
    det = sorted(range(len(p)), key=earliest.__getitem__)
    baseline = evaluate(data, det)
    visits = completions(p, det)
    dratio = max(Fraction(v, d) for v, d in zip(visits, earliest))
    expected = [0] * len(p)
    rows = baseline["queries"]
    queries = data["queries"]
    for row in rows:
        row["lottery"] = Fraction(0)
    seen = set()
    mass = Fraction(0)
    for prob, order in plan.support():
        ensure(prob > 0 and order not in seen, "duplicate or empty outcome")
        seen.add(order)
        mass += prob
        c = completions(p, order)
        for i, cost in enumerate(c):
            expected[i] += prob * cost
        for r, q in zip(rows, queries):
            r["lottery"] += prob * min((c[i] for i in q["hits"]), default=size)
    ensure(mass == 1 and len(seen) <= len(p), "lottery support")
    ensure(list(plan.expected) == expected, "wrong probabilities")
    ensure(max(x/d for x, d in zip(expected, earliest)) == plan.ratio, "expected bound")
    for r, q in zip(rows, queries):
        best = min((earliest[i] for i in q["hits"]), default=size)
        verify = min((visits[i] for i in q["hits"]), default=size)
        ensure(best == r["best"] and verify == r["extra"], "wrong baseline")
        ensure(r["extra"] <= best * dratio and r["lottery"] <= best * plan.ratio,
               "bound violation")
        r["uniform"] = Fraction(*r["uniform_fraction"])
    return baseline, dratio, plan.ratio, len(seen), len(plan.witness)


def table(rows, fields, names):
    print("| Query | Hits | " + " | ".join(names) + " |")
    print("|---|---:|" + "---:|" * len(fields))
    for r in rows:
        print(f'| {r["name"]} | {r["matches"]} | ' + " | ".join(
            f'{float(r[k]):,.1f}' if isinstance(r[k], Fraction) else f'{r[k]:,}' for k in fields) + " |")


def main():
    data = load()
    base, dr, rr, count, witness = measure(data)
    rows = base["queries"]
    top = base["all"]
    print("# How much of the source tree gets read?\n")
    print("[Plan](PROTOCOL.md) · [Queries](plan.json) · [Stored matches](fixture.json)\n")
    print(f'{len(data["costs"])} files, {len(rows)} literal queries, {top["misses"]} misses. '
          'Each file costs its full length, including a file containing a hit. '
          'The reported expectations integrate over every outcome. '
          'The work model excludes planning, sampling and file access overhead.\n')
    print(f'Over all possible singleton matches, the optimal deterministic factor is '
          f'{float(dr):.6f} ({dr}). The optimal expected factor is {float(rr):.6f} ({rr}). '
          f'The witness has {witness} blocks. The exact lottery uses {count} permutations.\n')
    print('## Totals over the 32 queries\n')
    print('| Strategy | Bytes | Natural / strategy | Strategy / best per query |\n|---|---:|---:|---:|')
    for name, cost in [*top["by_order"].items(),
                       ("Uniform draw", sum(r["uniform"] for r in rows)),
                       ("Deadline order", top["extra"]),
                       ("Minimax lottery", sum(r["lottery"] for r in rows)),
                       ("Best per query", top["best_per_query"])]:
        print(f'| {name} | {float(cost):,.1f} | {float(top["natural"]/cost):.4f} '
              f'| {float(cost/top["best_per_query"]):.4f} |')
    print('\n## Work by family\n')
    print('Best single picks one supplied order after seeing the entire family. '
          'Best per query can pick a different supplied order each time.\n')
    print('| Family | Queries | Misses | Natural | Best single | Best per query | Uniform | Deadline | Lottery |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for name, scores in base["families"].items():
        subset = [r for r in rows if r["family"] == name]
        print(f'| {name} | {len(subset)} | {scores["misses"]} | {scores["natural"]:,} | '
              f'{scores["best"]:,} | {scores["best_per_query"]:,} | '
              f'{float(sum(r["uniform"] for r in subset)):,.1f} | {scores["extra"]:,} | '
              f'{float(sum(r["lottery"] for r in subset)):,.1f} |')
    print('\n## Individual queries\n')
    print('Every column measures bytes. Uniform and lottery display expected bytes rounded to the nearest tenth. '
          'Best uses a different supplied order for each query.\n')
    table(rows, ("natural", "best", "uniform", "extra", "lottery"),
          ("Natural", "Best", "Uniform", "Deadline", "Lottery"))
    print('\n## Cost relative to best supplied order on that query\n')
    print('Lower is better. An order outside the original eight can beat all eight.\n')
    print('| Query | Natural | Uniform | Deadline | Lottery |\n|---|---:|---:|---:|---:|')
    for r in rows:
        print(f'| {r["name"]} | ' + " | ".join(
            f'{float(r[k]/r["best"]):.4f}' for k in ("natural", "uniform", "extra", "lottery")) + " |")


if __name__ == "__main__":
    main()
