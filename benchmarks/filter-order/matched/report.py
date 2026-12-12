"""Validate the six matched runs and rebuild Markdown and optional long-form CSV."""
import argparse
import csv
from itertools import product
from math import isclose, prod
from pathlib import Path
from statistics import geometric_mean

import followup as f

C = ["C" + k for k in f.ORDERS]
N = ["N" + k for k in f.ORDERS]
FIXED = C + N


def matrix(folder):
    runs, inputs = [], {}
    for version, seed in product(f.VERSIONS, f.SEEDS):
        data = f.load(folder / f.filename(version, seed))
        f.require((data["version"], data["seed"]) == (version, seed), "wrong file label")
        for case in data["cases"]:
            key = seed, case["name"]
            stamp = (case["input_sha256"], case["truth_sha256"], case["truth_counts"])
            f.require(inputs.setdefault(key, stamp) == stamp, f"input or answer drift at {key}")
        runs.append(data)
    return runs


def timings(case, section=slice(None)):
    # Twice the median nanoseconds. Preserve exact half units and exact ties.
    rows = case["rounds"][section]
    t = {k: f.study.midpoint(r["ns"][k] for r in rows) for k in f.METHODS}
    t["C*"] = min(t[k] for k in C)
    t["N*"] = min(t[k] for k in N)
    t["*"] = min(t["C*"], t["N*"])
    return t


def gm(times, left, right):
    return geometric_mean(t[left] / t[right] for t in times)


def wtl(times, left, right):
    wins = sum(t[left] > t[right] for t in times)
    ties = sum(t[left] == t[right] for t in times)
    return f"{wins}/{ties}/{len(times)-wins-ties}"


def retained(times):
    wins = [t for t in times if t["A"] < t["C123"]]
    return f'{sum(t["A"] < t["N123"] for t in wins)}/{len(wins)}' if wins else "—"


def best(times, names, aggregate=prod):
    return min(names, key=lambda k: (aggregate(t[k] for t in times), k))


def summary(times):
    loop = gm(times, "C123", "N123")
    opportunity = gm(times, "N123", "N*")
    residual = gm(times, "N*", "A")
    overall = gm(times, "C123", "A")
    f.require(isclose(overall, loop * opportunity * residual, rel_tol=1e-12), "ratio decomposition")
    return (overall, loop, gm(times, "N123", "A"), opportunity, residual,
            gm(times, "C123", "B"), gm(times, "C*", "B"))


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|---|" + "---:|" * (len(header) - 1))
    for row in rows:
        f.require(len(row) == len(header), "table width")
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def case_details(cases, times):
    for case, t in zip(cases, times):
        yield [case["name"], case["size"], case["matches"],
               *(f"{t[k]/2000:.2f}" for k in ("C123", "N123", "A", "B")),
               best([t], C), best([t], N), f'{t["C123"]/t["A"]:.4f}',
               f'{t["N123"]/t["A"]:.4f}', f'{t["C123"]/t["B"]:.4f}']


def method_details(times):
    for k in ["A", "B"] + FIXED:
        reference = "N*" if k == "A" or k in N else "C*"
        total = sum(t[k] for t in times)
        yield [k, f"{total/2e6:.4f}", f'{sum(t["C123"] for t in times)/total:.4f}',
               f'{sum(t["N123"] for t in times)/total:.4f}', f'{gm(times, "C123", k):.4f}',
               wtl(times, "C123", k),
               f'{gm(times, "N123", k):.4f}', wtl(times, "N123", k),
               f"{gm(times, reference, k):.4f}", f'{gm(times, "*", k):.4f}',
               wtl(times, "*", k), f'{min(t["*"]/t[k] for t in times):.4f}']


def sections(runs):
    for split, names in f.SPLITS.items():
        for data in runs:
            cases = [c for c in data["cases"] if c["name"] in names]
            times = [timings(c) for c in cases]
            independent = f.audit.scores([c["rounds"] for c in cases], f.METHODS)
            f.require(all(t[k] == 2 * independent[k][i] for i, t in enumerate(times)
                          for k in f.METHODS), "median cross-check")
            yield data, split, cases, times


def write_csv(path, groups):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        refs = ("C123", "N123", "C*", "N*", "*")
        writer.writerow(["python", "seed", "split", "case", "rows", "matches", "method",
                         "median_ns", "audit_1", "audit_2", "audit_3", "C123_over_method",
                         "N123_over_method", "best_C_over_method", "best_N_over_method",
                         "best_fixed_over_method"])
        for data, split, cases, times in groups:
            for case, t in zip(cases, times):
                for k in f.METHODS:
                    ns = str(t[k] // 2) + (".5" if t[k] % 2 else "")
                    writer.writerow([data["python"], data["seed"], split, case["name"],
                                     case["size"], case["matches"], k, ns, *case["audit_calls"][k],
                                     *(format(t[r] / t[k], ".12g") for r in refs)])


def describe(groups):
    print("""# Matched filter loops

A is the previously selected method. B is secondary. C uses a comprehension and N uses nested filters. The digits give predicate order. C123 is the original control. C* and N* take each case's fastest fixed median within that style. Best takes the fastest of all twelve. These minima use hindsight.

Each case supplies 28 full calls per method. Ratios divide the left time by the right time. Above one favors the right. GM is the geometric mean across cases. W/T/L counts strict wins, exact ties and losses for the method being evaluated. Final and source cases, seeds and interpreters stay separate.

## Which wins survive a change of loop?

C123/A equals (C123/N123) × (N123/N*) × (N*/A), including after geometric averaging. These factors show the loop change at order 123, available order improvement in that loop and A's result against that hindsight choice. N123/A includes all of A's sampling, ordering and traversal costs. B uses comprehensions for its main scan.

Wins kept counts cases where A also beats N123 among its wins against C123 in these same runs. A dash means there were no such C123 wins. Each winning comparison uses strict inequality on exact medians.
""")
    table(["Split", "Python", "Seed", "C123/A", "C123/N123", "N123/A", "N123/N*", "N*/A",
           "C123/B", "C*/B", "A vs N123 W/T/L", "Wins kept"],
          ([split, d["python"], d["seed"], *(f"{x:.4f}" for x in summary(times)),
            wtl(times, "N123", "A"), retained(times)] for d, split, cases, times in groups))
    print("## Sensitivity to order and rotation\n")
    print("The loop GM weights every fixed order and case equally. Each cycle independently "
          "covers all 14 timing positions. The cycles reuse inputs and give a stability check. "
          "Single fixed choices minimize the product or sum of medians across the split.\n")
    sensitivity = []
    for d, split, cases, times in groups:
        w = len(f.METHODS)
        cycles = [[timings(c, slice(i*w, (i+1)*w)) for c in cases] for i in range(d["cycles"])]
        loop = geometric_mean(t[c] / t[n] for t in times for c, n in zip(C, N))
        sensitivity.append([split, d["version"], d["seed"], f"{loop:.4f}",
                            *(f'{gm(block, "N123", "A"):.4f}' for block in cycles),
                            *(f'{gm(block, "C123", "B"):.4f}' for block in cycles),
                            f'{gm(times, "B", "A"):.4f}', wtl(times, "B", "A"),
                            best(times, FIXED), best(times, FIXED, sum)])
    table(["Split", "Python", "Seed", "Loop GM C/N", "N123/A 1", "N123/A 2",
           "C123/B 1", "C123/B 2", "B/A", "A vs B W/T/L", "Single GM", "Single sum"], sensitivity)
    print("## Cases and methods\n")
    print("Case times are medians in microseconds. The second table compares C/N at each "
          "identical order. Method totals add the case medians in milliseconds. C sum and N sum divide "
          "the C123 and N123 totals by the method total. Style uses N* for A and N, C* for B and C. "
          "Worst is the smallest Best/method ratio across cases.\n")
    for d, split, cases, times in groups:
        tag = f.filename(d["version"], d["seed"])
        print(f'### {split.title()} · CPython {d["python"]} · seed {d["seed"]}\n')
        print(f'[Raw JSON](raw/{tag}) · {d["machine"]} {d["os"]}\n')
        table(["Batch", "Rows", "Kept", "C123 µs", "N123 µs", "A µs", "B µs", "C*", "N*",
               "C123/A", "N123/A", "C123/B"], case_details(cases, times))
        table(["Batch", *f.ORDERS], ([case["name"], *(f"{t[c]/t[n]:.4f}" for c, n in zip(C, N))]
                                    for case, t in zip(cases, times)))
        table(["Method", "Total ms", "C sum", "N sum", "C123 GM", "W/T/L", "N123 GM", "W/T/L",
               "Style GM", "Best GM", "W/T/L", "Worst"], method_details(times))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=f.HERE / "raw")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    groups = list(sections(matrix(args.raw)))
    if args.csv:
        write_csv(args.csv, groups)
    describe(groups)


if __name__ == "__main__":
    main()
