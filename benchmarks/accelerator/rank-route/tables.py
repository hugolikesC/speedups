"""Render the route decision and every job median from the locked observations."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from driver import CALLS, CODES, CONTROLS, GROUPS, METHODS, VERSIONS, read, verify


def twice(series):
    ordered = sorted(series)
    return ordered[6] + ordered[7]


def report():
    plan, builds = verify()
    jobs = {(j["panel"], j["code"]): j for j in plan["jobs"]}
    decisions, text = [], []
    for v in VERSIONS:
        values = {job: {m: twice(row[m]) for m in METHODS} for job, row in builds[v].items()}
        for row in values.values():
            row["Hindsight"] = min(row["Columns"], row["Getters"])
        version = read(f"modules{v}.json")["python"]
        text.extend([f"## CPython {version}", ""])
        for group in GROUPS:
            rows = {code: values[group, code] for code in CODES}

            def total(m):
                return sum(r[m] for r in rows.values())

            auto = total("Automatic")
            best = min(CONTROLS, key=total)
            selected = sum(jobs[group, c]["route"] == "Columns" for c in CODES)
            if group == "Natural":
                decisions.append(10 * total(best) >= 11 * auto)
            text += [
                f"### {group} requests",
                "",
                f"The fastest fixed control was {best}. It took **{total(best)/auto:.4f}×** "
                f"the time of Automatic. The rule selected the column engine for {selected} "
                f"jobs and the grouping engine for {len(CODES)-selected}.",
                "",
                "| Method | Sum of medians, ms | Ratio to Automatic | Automatic W / T / L | Weakest ratio |",
                "| --- | ---: | ---: | ---: | ---: |",
                f"| Automatic | {auto/2e6:.5f} | 1.0000× | — | — |",
            ]
            for m in (*CONTROLS, "Hindsight"):
                diffs = [r[m] - r["Automatic"] for r in rows.values()]
                counts = (sum(t > 0 for t in diffs), diffs.count(0), sum(t < 0 for t in diffs))
                ratios = {c: r[m] / r["Automatic"] for c, r in rows.items()}
                worst = min(CODES, key=ratios.get)
                text.append(f"| {m} | {total(m)/2e6:.5f} | {total(m)/auto:.4f}× | "
                            f"{counts[0]} / {counts[1]} / {counts[2]} | {ratios[worst]:.4f}× on {worst} |")
            text += ["", "Median milliseconds per call, in application order.", "",
                     "| Job | Limit | " + " | ".join(METHODS) + " |",
                     "| --- | ---: |" + " ---: |" * len(METHODS)]
            for code, row in rows.items():
                k = jobs[group, code]["limit"]
                text.append(f"| [{code}](new/{code}.py) | {k if k is not None else 'all'} | "
                            + " | ".join(f"{row[m]/2e6:.5f}" for m in METHODS) + " |")
            text.append("")
    head = [
        "# Can one ranking rule choose between two engines?",
        "",
        "[Plan](PLAN.md) · [Jobs and schedules](jobs.json) · [3.13 data](py313.json) · "
        "[3.15 data](py315.json) · [3.13 build](modules313.json) · [3.15 build](modules315.json)",
        "",
        f"**Automatic {'met' if all(decisions) else 'missed'} the 1.10× target.** Only the 99 "
        "natural requests determine the decision. The fastest single fixed control must take at "
        "least 1.10× the time of Automatic on each build. First 16 and Full use different rows "
        "in the same applications and are descriptive.",
        "",
        f"Every one of {CALLS*2:,} measured calls returned the expected objects in order. "
        "Rows, package modules and the accelerator were ready. Each time covers one call, "
        "including routing and returning the tuple. The clock excludes installation, process "
        "startup and preparing control getters. The 4,096-row jobs ran on one Apple Silicon Mac.",
        "",
        "Totals sum the 99 job medians of 14 calls each. Ratios divide the comparison time by "
        "Automatic, using unrounded medians. Above one favors Automatic. Counts compare job "
        "medians. The weakest ratio identifies the least favorable job for Automatic. Hindsight "
        "selects the quicker of Columns and Getters per job at zero cost using the recorded "
        "medians. This comparison is unavailable at first use.",
        "",
    ]
    return "\n".join(head + text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    rendered = report().encode()
    if args.check:
        if args.check.read_bytes() != rendered:
            raise SystemExit("Recorded table or decision differs")
        print("Rebuilt all panel tables and the combined decision")
    else:
        sys.stdout.buffer.write(rendered)
