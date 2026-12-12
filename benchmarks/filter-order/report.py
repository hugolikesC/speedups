"""Rebuild every comparison from the saved rotations, with two independent checks."""
from math import isclose
from statistics import geometric_mean, median

import study
from review import audit


def evidence(split, repeat):
    filename = split + ("-repeat" if repeat else "") + ".json"
    raw = (study.BASE / filename).read_bytes()
    checked = audit.verify(raw, lambda path: (study.BASE / path).read_bytes())
    data = audit.parse(raw)
    study.require(data["split"] == split and data["seed"] == study.PLAN["seeds"][repeat],
                  "split or seed in " + filename)
    study.require(study.verify(data) == checked["top"], "automatic ranking")
    methods = data["methods"]
    fixed = list(study.FIXED)
    times = {k: [study.midpoint(row["ns"][k] for row in c["rounds"])
                 for c in data["cases"]] for k in methods}
    chosen = study.choice()
    best = [min(fixed, key=lambda k: (times[k][j], k)) for j in range(len(data["cases"]))]
    ideal = [times[k][j] for j, k in enumerate(best)]
    single = min(fixed, key=lambda k: (sum(times[k]), k))
    direct = times["123"]
    focus = times[chosen]
    print(f'## {split.title()} with seed {data["seed"]}')
    print(f'\n[Raw timings]({filename}) · {len(focus)} batches · '
          f'CPython {data["python"]} on {data["machine"]} {data["os"]}. '
          f'The highest automatic score here belongs to **{checked["top"]}**. '
          f'The locked method is **{chosen}**.\n')
    print('| Method | Total ms | GM vs 123 | W/T/L | GM vs best | W/T/L | Median vs best | Worst vs best |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|')

    def counts(a, b):
        win = sum(x > y for x, y in zip(a, b))
        tie = sum(x == y for x, y in zip(a, b))
        return f"{win}/{tie}/{len(a)-win-tie}"

    for k in methods:
        ds = [x/y for x, y in zip(direct, times[k])]
        ratios = [x/y for x, y in zip(ideal, times[k])]
        gd, gb = geometric_mean(ds), geometric_mean(ratios)
        study.require(isclose(gd, checked["all_geomeans_vs_123"][k], rel_tol=1e-12),
                      "independent direct ratio")
        if k == checked["focus"]:
            study.require(isclose(gb, checked["vs_case_fixed"]["geomean"], rel_tol=1e-12),
                          "independent best ratio")
        name = f"**{k}**" if k == chosen else k
        print(f'| {name} | {sum(times[k])/2e6:.3f} | {gd:.6f} | {counts(direct, times[k])} '
              f'| {gb:.6f} | {counts(ideal, times[k])} | {median(ratios):.4f} | {min(ratios):.4f} |')
    print(f'\nThe single order with the smallest total is **{single}** at {sum(times[single])/2e6:.3f} ms. '
          f'The best fixed order per case totals {sum(ideal)/2e6:.3f} ms. '
          f'For {chosen}, ratios of totals are {sum(direct)/sum(focus):.4f}× vs original, '
          f'{sum(times[single])/sum(focus):.4f}× vs the single order '
          f'and {sum(ideal)/sum(focus):.4f}× vs the per-case choice.\n')
    print('| Batch | Rows | Kept | 123 µs | Order | Best µs | ' + chosen + ' µs | vs 123 | vs best |')
    print('|---|---:|---:|---:|---|---:|---:|---:|---:|')
    for i, c in enumerate(data["cases"]):
        print(f'| {c["name"]} | {c["size"]} | {c["matches"]} | {direct[i]/2000:.2f} | {best[i]} '
              f'| {ideal[i]/2000:.2f} | {focus[i]/2000:.2f} | {direct[i]/focus[i]:.4f} | '
              f'{ideal[i]/focus[i]:.4f} |')
    print()


def main():
    print("""# Three filters in any order

[Plan and code](README.md) · [Interpretation](SUMMARY.md) · [Audit](review/README.md)

All times are medians of 20 full calls. A ratio divides the comparison time by the method time. Above one means faster. GM gives each batch equal weight on a log scale. W/T/L counts strict wins, exact ties and losses. Median and worst are ratios over batches. The six numbered methods use fixed orders. Best takes their minimum time separately for each batch.

A was selected on the first selection seed alone. Both final runs and both source runs keep A, even when another automatic method scored higher. Totals add one median from each case. The order minimizing the sum can differ from the order maximizing the geometric mean.\n""")
    for split in ("final", "source", "selection"):
        for repeat in (0, 1):
            evidence(split, repeat)


if __name__ == "__main__":
    main()
