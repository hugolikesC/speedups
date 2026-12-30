"""Rebuild all comparisons from the original durations."""

import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from driver import CONTROLS, METHODS, VERSIONS, read, verify


def report():
    plan, builds = verify()
    jobs = plan["jobs"]
    text = [
        "# Selecting a prefix with and without column numbers",
        "",
        "[Plan](PLAN.md) · [Engine](engine/README.md) · [Applications and schedules](jobs.json) · "
        "[3.13 durations](py313.json) · [3.15 durations](py315.json)",
        "",
        "Fifteen new synthetic applications supplied 30 jobs with their own limits. Separately, "
        "99 familiar applications with new inputs each returned 16 of 4,096 rows. All 59,916 calls "
        "returned the expected objects in order. Each duration includes one call with ready rows "
        "and loaded modules. The clock excludes process startup, imports, input construction, "
        "column declaration and output checking. All runs used one Apple Silicon Mac.",
        "",
        "Use the median of 20 calls on each new job or 22 on each familiar job. Totals sum those "
        "medians with one occurrence of each job. Ratios use the unrounded totals. A ratio above "
        "one favors the contender in that comparison. The best fixed control is the one with the "
        "lowest total among eight general alternatives. The time to develop 99 specialists is "
        "outside the clock.",
        "",
    ]
    primary, routing = [], []
    fresh = [i for i, job in enumerate(jobs) if job["fresh"]]
    small = [i for i in fresh if jobs[i]["n"] == 64]
    large = [i for i in fresh if jobs[i]["n"] == 4096]
    familiar = [i for i, job in enumerate(jobs) if not job["fresh"]]
    groups = [("New, both sizes", fresh), ("New, 64", small), ("New, 4,096", large),
              ("Familiar, first 16", familiar)]
    for v in VERSIONS:
        med = [{m: median(times) for m, times in row.items()} for row in builds[v]]

        def total(m, group):
            return sum(med[i][m] for i in group)

        def ratio(a, b, group=fresh):
            return total(a, group) / total(b, group)

        best = min(CONTROLS, key=lambda m: total(m, fresh))
        main = ratio(best, "Columns")
        one, two = (ratio(m, "BySize") for m in ("Radix", "Chains"))
        primary.append(main >= 1.10)
        routing.append(min(one, two) > 1)
        text.extend([
            "## CPython " + read(f"modules{v}.json")["python"],
            "",
            f"On the new jobs the fastest fixed general control was {best}. Its time divided by "
            f"Columns was **{main:.4f}×**. Radix and Chains took {one:.4f}× and {two:.4f}× "
            "the BySize time respectively.",
            "",
            "### Sum of job medians in milliseconds",
            "",
            "| Method | " + " | ".join(name for name, _ in groups) + " |",
            "| --- | ---: | ---: | ---: | ---: |",
        ])
        for method in (*METHODS, "Specialist"):
            values = [f"{total(method, group)/1e6:.5f}" if method in med[group[0]] else "—"
                      for _, group in groups]
            text.append(f"| {method} | " + " | ".join(values) + " |")
        text.extend([
            "",
            "### Wins, ties and losses",
            "",
            "The final column shows the contender's weakest ratio and the application where it "
            "occurred. The number in parentheses is the input size.",
            "",
            "| Jobs | Baseline | Contender | Ratio | W / T / L | Weakest ratio |",
            "| --- | --- | --- | ---: | ---: | ---: |",
        ])
        for name, group in groups:
            quickest = min(CONTROLS, key=lambda m: total(m, group))
            pairs = [(quickest, "Columns"), ("Chains", "Frontier"), ("Frontier", "Columns"),
                     ("Getters", "Columns"), ("Simple", "Columns")]
            if group is familiar:
                pairs.append(("Specialist", "Columns"))
            else:
                pairs.extend([("Chains", "BySize"), ("Radix", "BySize")])
            for a, b in dict.fromkeys(pairs):
                wins = sum(med[i][b] < med[i][a] for i in group)
                ties = sum(med[i][b] == med[i][a] for i in group)
                losses = len(group) - wins - ties
                idx = min(group, key=lambda i: med[i][a] / med[i][b])
                weak = jobs[idx]
                text.append(f"| {name} | {a} | {b} | {ratio(a, b, group):.4f}× | "
                            f"{wins} / {ties} / {losses} | {med[idx][a]/med[idx][b]:.4f}×, "
                            f"{weak['code']} ({weak['n']}) |")
        text.extend(["", "### Every median in microseconds", "",
                     "Column numbers start at zero. A dash means the original function was "
                     "retained. Each job links to the generating code.", ""])
        for name, group in (groups[0], groups[-1]):
            names = METHODS if group is fresh else (*METHODS, "Specialist")
            text.extend(["#### " + name, "", "| Job | Rows | Limit | Fields | " +
                         " | ".join(names) + " |", "| --- | ---: | ---: | --- |" + " ---: |" * len(names)])
            for i in group:
                job = jobs[i]
                cols = ", ".join(str(k) if k is not None else "–" for k in job["fields"])
                limit = "all" if job["limit"] is None else job["limit"]
                ref = f"[{job['code']}]({job['source']})"
                numbers = " | ".join(f"{med[i][m]/1e3:.4f}" for m in names)
                text.append(f"| {ref} | {job['n']} | {limit} | {cols} | {numbers} |")
            text.append("")
    text[4:4] = [
        f"**Columns {'met' if all(primary) else 'missed'} the 1.10× target.** "
        f"BySize {'beat both fixed methods on both builds' if all(routing) else 'missed its two-build target'}. "
        "Both decisions use only the new group.",
        "",
    ]
    return "\n".join(text).rstrip() + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    rendered = report()
    if args.check:
        if args.check.read_bytes() != rendered.encode():
            raise SystemExit("Results differ")
        print("Verified both decisions and all job medians")
    else:
        print(rendered, end="")
