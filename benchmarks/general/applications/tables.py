"""Print Markdown from the two locked application records without running a workload."""

import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import driver as d
from app_trials import CODES, FAMILY, METHODS, SEEDS, need


def _measurements(family, job, field):
    # Twice the median of ten observations. Use exact integers through comparisons.
    times = {}
    for name in METHODS[family]:
        samples = sorted(row[order.index(name)][field]
                         for order, row in zip(job["order"][1:], job["ns"]))
        times[name] = samples[4] + samples[5]
    times["General"] = min(times[name] for name in METHODS[family][:3])
    times["All"] = min(times["General"], times["Special"])
    return times


def _jobs(records, codes, field):
    out = {}
    for code in codes:
        family = FAMILY[code]
        for seed in SEEDS:
            raw = records["entries"][code]["jobs"][str(seed)]
            out[code, seed] = _measurements(family, raw, field)
    return out


def _ratios(jobs, baseline, package):
    return [Fraction(row[baseline], row[package]) for row in jobs.values()]


def _gm(values):
    return exp(fsum(log(float(x)) for x in values) / len(values))


def _marks(values):
    wins = sum(r > 1 for r in values)
    ties = sum(r == 1 for r in values)
    return f"{wins}/{ties}/{len(values)-wins-ties}"


def _summary(records, codes, family):
    methods = METHODS[family]
    package = methods[-1]
    lines = [f"### CPython {records['runtime']['python']}", "",
             "| Cost | Method | Sum ms | GM / package | Package W/T/L | Min | Max |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for field, kind in enumerate(("Full", "First")):
        jobs = _jobs(records, codes, field)
        for method in (*methods, "General", "All"):
            ratios = _ratios(jobs, method, package)
            total = sum(r[method] for r in jobs.values()) / 2_000_000
            tally = _marks(ratios) if method != package else "—"
            lines.append(f"| {kind} | {method} | {total:.3f} | {_gm(ratios):.3f} | "
                         f"{tally} | {float(min(ratios)):.3f} | {float(max(ratios)):.3f} |")
        if not field:
            worst = min(jobs, key=lambda key: Fraction(jobs[key]["General"], jobs[key][package]))
            minimum = jobs[worst]["General"] / jobs[worst][package]
    lines += ["", f"The lowest full General ratio is {minimum:.3f} on {worst[0]} "
              f"with seed {worst[1]}.", ""]
    return lines


def _coverage(first, second):
    groups = {"RANK": [], "SNAP": []}
    incomplete = {}
    for code in CODES:
        a, b = first["entries"][code], second["entries"][code]
        if a["status"] == "missing" and b["status"] == "missing":
            incomplete[code] = "Missing at freeze"
            continue
        issues = []
        for version, result in (("3.13", a), ("3.15", b)):
            if result["status"] != "ok":
                issues.append(version + " " + d.status(code, result))
        if not issues and d.wire(d.logical(a)) != d.wire(d.logical(b)):
            issues.append("Label, input or answer differs across versions")
        if issues:
            incomplete[code] = " / ".join(issues)
        else:
            groups[FAMILY[code]].append(code)
    return groups, incomplete


def _detail(first, second, family, codes):
    methods = METHODS[family]
    package = methods[-1]
    prior = methods[2]
    wins = [0, 0]
    rows = []
    for code in codes:
        ratios = []
        paired = {"General": [], "All": []}
        for record in (first, second):
            jobs = _jobs(record, [code], 0)
            for label in (prior, "General", "Special", "All"):
                values = _ratios(jobs, label, package)
                ratios.append(f"{_gm(values):.3f}")
                if label in paired:
                    paired[label].extend(values)
        for i, label in enumerate(("General", "All")):
            wins[i] += min(paired[label]) > 1
        title = first["entries"][code]["label"]
        rows.append(f"| [{code}]({code}/workload.py) | {title} | " + " | ".join(ratios) +
                    f" | {_marks(paired['All'])} |")
    suffix = " | ".join(f"{v} {name}" for v in ("3.13", "3.15")
                        for name in (prior, "General", "Special", "All"))
    return [f"{package} beats General on all four full comparisons for {wins[0]} of {len(codes)} "
            f"applications and All on all four for {wins[1]}. Each cell below is the full GM "
            "over two seeds. Final tally uses All across both seeds and both versions.", "",
            "| Slot | Application | " + suffix + " | W/T/L |",
            "|---|---|" + "---:|" * 9, *rows, ""]


def render(first, second):
    need(first["freeze"] == second["freeze"], "different studies")
    left, right = first["runtime"], second["runtime"]
    need(left["python"].startswith("3.13.") and right["python"].startswith("3.15.")
         and all(left[k] == right[k] for k in ("machine", "os")), "expected matched 3.13 and 3.15")
    groups, missing = _coverage(first, second)
    lines = [
        "# Complete online application comparisons", "",
        f"Both versions completed {len(CODES)-len(missing)} of {len(CODES)} targets with matching "
        f"labels, inputs and results. Freeze `{first['freeze']}`. Recorded platform "
        f"{left['os']} {left['machine']}.", "",
        "Each ratio divides a reference median by the package median on the same job. "
        "Above one favors the package. GM weights every seed and application equally. "
        "Sums of medians give more weight to long jobs. W/T/L counts strict package wins, ties "
        "and losses before rounding. First covers construction through the first reply. Full "
        "includes all replies and release. Each median uses ten balanced readings after warmup.",
        "",
        "General picks the lowest median of the two simple controls and the prior selected method "
        "for each job and cost. All also includes the application-specific Special. These are "
        "hindsight comparisons. The seeds repeat an application design. Results apply to "
        "these synthetic jobs. See [PLAN.md](PLAN.md).", "",
    ]
    for family, codes in groups.items():
        methods = METHODS[family]
        total = sum(f == family for f in FAMILY.values())
        lines += [f"## {methods[-1]}", "",
                  f"{len(codes)} of {total} applications, {2*len(codes)} jobs per interpreter. "
                  f"General compares {methods[0]}, {methods[1]} and {methods[2]}.", ""]
        if codes:
            lines += _summary(first, codes, family)
            lines += _summary(second, codes, family)
            lines += _detail(first, second, family, codes)
    lines += ["## Missing or invalid evidence", ""]
    if missing:
        lines += ["| Slot | Family | Reason |", "|---|---|---|"]
        lines.extend(f"| {code} | {FAMILY[code]} | {note} |" for code, note in missing.items())
    else:
        lines.append("All slots have complete paired evidence.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    args = parser.parse_args()
    paths = args.paths or [HERE / "py313.json", HERE / "py315.json"]
    if len(paths) != 2:
        parser.error("expected 3.13 and 3.15 recordings")
    freeze = d.locked(args.held_directory)
    print(render(*(d.verify(d.read(path), freeze) for path in paths)), end="")


if __name__ == "__main__":
    main()
