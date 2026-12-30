"""Render the complete comparison from checked records using no installed wheel."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contest import MANIFEST, NAMES, binary, case_file, checksum, verify


def label(k):
    return "All rows" if k is None else f"First {k}"


def report():
    plan, builds = verify()
    rows = len(plan["cases"])
    lines = [
        "# One general ranking method against application specialists", "",
        f"Each of the {rows} included applications has its own Specialist. "
        "Native uses one bundled implementation throughout. "
        "The [test plan](PLAN.md) lists the methods and the timing boundary.", "",
        "## Coverage", "",
    ]
    if plan["excluded"]:
        lines.extend(f"- **{code}** — {why}" for code, why in plan["excluded"].items())
    else:
        lines.append("All 99 applications participated. There were no exclusions.")
    lines += [
        "",
        f"Each build contributes {rows*100:,} measured rankings. "
        "Each timing covers one call with modules loaded and 2,048 rows in memory. "
        "The job value is the median of ten calls. Totals sum those medians. "
        "A ratio above one means the named method was faster than Native. "
        "Wins, ties and losses compare the unrounded job medians.", "",
        "| Python | Request | Method | Total ms | Native time ÷ method time | Wins | Ties | Losses |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for v, jobs in builds.items():
        for k in (None, 16):
            values = [row for (code, limit), row in jobs.items() if limit == k]
            baseline = sum(r["Native"] for r in values)
            for name in NAMES:
                total = sum(r[name] for r in values)
                wins = sum(r[name] < r["Native"] for r in values)
                ties = sum(r[name] == r["Native"] for r in values)
                score = f"{wins} | {ties} | {rows-wins-ties}" if name != "Native" else "— | — | —"
                lines.append(f"| {binary(v)['python']} | {label(k)} | {name} | {total/2e6:.6f} "
                             f"| {baseline/total:.5f}× | {score} |")
    lines += [
        "", "## Recorded inputs and timings", "",
        f"- [Inputs, source hashes, positions and schedules]({MANIFEST}) " +
        "`" + checksum(MANIFEST) + "`",
    ]
    for v in builds:
        path = f"py{v}.json"
        lines.append(f"- [Python {binary(v)['python']}]({path}) " +
                     "`" + checksum(path) + "`")
    lines += [
        "", "## Every application", "",
        "The application code opens its generator. The method name opens the specialist source. "
        "All five time columns are milliseconds. The last column divides Native time by "
        "Specialist time. Rounding is for display only.",
    ]
    for v, jobs in builds.items():
        for k in (None, 16):
            lines += [
                "", f"### Python {binary(v)['python']} · {label(k)}", "",
                "| App | Specialist method | Pairs | Buckets | Portable | Native | Specialist | Ratio |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
            for case in plan["cases"]:
                code = case["code"]
                title = " ".join(case["title"].split()).replace("|", r"\|")
                ns = jobs[code, k]
                cells = " | ".join(f"{ns[m]/2e6:.6f}" for m in NAMES)
                ratio = ns["Native"]/ns["Specialist"]
                lines.append(f"| [{code}]({case_file(code)}) | [{title}](entries/{code}.py) "
                             f"| {cells} | {ratio:.5f}× |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    data = report().encode("utf-8")
    if args.check:
        if data != args.check.read_bytes():
            raise SystemExit("Table differs from the sealed comparison")
        print("Verified every table and recording fingerprint")
    else:
        sys.stdout.buffer.write(data)
