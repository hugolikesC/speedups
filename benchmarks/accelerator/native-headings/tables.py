"""Render all observations and the registered primary decision from the source archive."""
import argparse
from fractions import Fraction
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p


def duration(ns):
    if len(ns) != 6:
        return f"incomplete ({len(ns)}/6)"
    centre = median(map(Fraction, ns))
    value = str(int(centre)) if centre.denominator == 1 else f"{int(centre)}.5"
    return f"{value} ({min(ns)}–{max(ns)})"


def contrast(values):
    if not values:
        return ["—", "—", "—"]
    wins = sum(x > 1 for x in values)
    ties = values.count(1)
    return [f"{float(median(values)):.5f}", f"{float(min(values)):.5f}–{float(max(values)):.5f}",
            f"{wins}/{ties}/{len(values)-wins-ties}"]


def report(lock, probes, records):
    decisions = {
        "inconclusive": "The primary comparison is inconclusive because a required observation failed.",
        "win": "Native met the first-use criterion against both controls on both builds.",
        "criterion missed": "Native did not meet all four first-use comparisons required for a win.",
    }
    lines = ["# First import and batch indexing with a built extension", "",
             "**"+decisions[p.decision(records)]+"**", "",
             "The primary comparison uses 2,003 previously seen repository pages. First charges "
             "the selected module import through the complete ordered answer. Both Python controls "
             "have valid bytecode caches. The extension is already built. These measurements "
             "cannot establish an installation gain or transfer to unseen repositories.", "",
             "## Primary decision on Transfer in First", "",
             "| CPython | Control | Paired median | Ratio range | Native W/T/L |",
             "| --- | --- | --- | --- | --- |"]
    for data in records:
        _, ratios = p.cell(data, "Transfer", "First")
        for name, values in ratios.items():
            lines.append("| " + " | ".join([data["runtime"]["python"], name, *contrast(values)]) + " |")
    lines += ["", "Each ratio divides the control time by Native time in the same round. "
              "Above one favors Native. A win requires all four medians strictly above one before "
              "rounding. Ranges and wins, ties and losses use the six matched rounds. A dash "
              "marks an unavailable comparison.", "", "## One-off builds", "",
              "| CPython | Build subprocess ns |", "| --- | --- |"]
    for probe in probes:
        lines.append(f"| {probe['runtime']['python']} | {probe['build_ns']} |")
    lines += ["", "Each duration covers a single local invocation of the extension builder. "
              "The build, preparation of Python files, interpreter startup, data loading and "
              "answer validation are outside both batch intervals.", "",
              "## Inputs", "", "| Panel | Pages | Bytes | Headings | Empty indexes |",
              "| --- | --- | --- | --- | --- |"]
    for name in p.PANELS:
        info = lock["panels"][name]
        lines.append(f"| {name} | {info['pages']:,} | {info['bytes']:,} | "
                     f"{info['headings']:,} | {info['empty']:,} |")
    lines += ["", "Stress contains fifteen deliberately constructed strings. DA, DF and DM "
              "are singleton repeats from Stress. Corners contains short correctness examples. "
              "Prepared times one complete batch with the selected module ready and no warmup "
              "call. Each observation has a fresh process on one arm64 Mac. System caches may persist.",
              "", "## All results", "",
              "Durations are median nanoseconds with minimum and maximum in parentheses. "
              "The Transfer rows in First repeat the primary data. See the [plan](PLAN.md) and "
              "[reproduction instructions](README.md)."]
    for mode in p.MODES:
        for data in records:
            lines += ["", f"### {mode} on CPython {data['runtime']['python']}", "",
                      "| Panel | Control | Control ns | Native ns | Paired median | Ratio range | Native W/T/L |",
                      "| --- | --- | --- | --- | --- | --- | --- |"]
            for name in p.PANELS:
                times, paired = p.cell(data, name, mode)
                for ctrl, pairs in paired.items():
                    row = [name, ctrl, duration(times[ctrl]), duration(times["Native"]), *contrast(pairs)]
                    lines.append("| " + " | ".join(row) + " |")
    errors = [f"- {d['runtime']['python']} {r['panel']} {r['mode']} round {r['round']} "
              f"{r['arm']} recorded {r['status']}." for d in records for r in d["rows"]
              if r["status"] not in ("ok", "stopped")]
    lines += ["", "## Qualification and failures", "",
              "All three arms passed the 2,348-page qualification on both builds. Native "
              "also matched the page-by-page API.", ""]
    lines += errors or ["All 432 timed batches produced the complete expected answer."]
    if errors:
        lines += ["", "Rounds start at zero. The raw records keep each later omitted call "
                  "for the failed arm in its panel, condition and build."]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--out", type=Path)
    group.add_argument("--check", type=Path)
    args = parser.parse_args()
    lock, _, probes, records = p.archive()
    raw = report(lock, probes, records).encode()
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw)
    elif args.check:
        p.need(raw == args.check.read_bytes(), "table mismatch")
        print("Verified", args.check.name)
    else:
        print(raw.decode(), end="")
