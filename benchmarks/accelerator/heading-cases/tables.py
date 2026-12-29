"""Render every primary contrast and the separate gate check from the local archive."""
import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p


def ratio(pairs):
    return f"{float(median(pairs)):.4f}" if pairs else "—"


def result_table(record, mode, results, cases):
    prepared = mode == "Prepared"
    extra = " MiB/s R, DL, G |" if prepared else ""
    out = ["", f"## {mode} on CPython {record['runtime']['python']}", "",
           "| Case | R µs | DL µs | G µs | R/DL | Range | W/T/L | R/G | DL/G | Gate target |"+extra,
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"+(" --- |" if prepared else "")]
    for row in results:
        if row["build"] != record["build"] or row["mode"] != mode:
            continue
        code = row["code"]
        primary = row["primary"]
        values = []
        speeds = []
        for arm in p.ARMS:
            times = row["times"][arm]
            per_page = median(times)/(8 if prepared else 1) if len(times) == 6 else None
            values.append(f"{per_page/1000:.2f}" if per_page else "—")
            speeds.append(f"{cases[code]['bytes'] * 1e9 / (2**20 * per_page):.1f}" if per_page else "—")
        if primary:
            wins = sum(x > 1 for x in primary)
            ties = primary.count(1)
            span = f"{float(min(primary)):.4f}–{float(max(primary)):.4f}"
            count = f"{wins}/{ties}/{6-wins-ties}"
        else:
            span = count = "—"
        dl = "**"+ratio(primary)+"**" if row["severe"] else ratio(primary)
        target = {True: "met", False: "missed", None: "—"}[row["passed"]]
        fields = [code, *values, dl, span, count, ratio(row["routed"]), ratio(row["additional"]), target]
        if prepared:
            fields.append(", ".join(speeds))
        out.append("| " + " | ".join(fields) + " |")
    return out


def report(lock, records):
    cases = lock["cases"]
    rows = list(p.cells(records))
    completed = [r for r in rows if r["primary"]]
    severe = [r for r in completed if r["severe"]]
    faster = sum(median(r["primary"]) > 1 for r in completed)
    unmet = sum(r["passed"] is False for r in rows)
    out = ["# Stress results for DL and a separate routing rule", "",
           f"DL was faster by the paired median in {faster} of {len(completed)} complete comparisons. "
           f"**{len(severe)} had a severe loss** with a paired Reference/DL median at or below 0.50. "
           f"{90-len(completed)} of the 90 planned primary comparisons were incomplete.", "",
           "These are designed strings that deliberately stress heading and fence recognition. "
           "The counts say nothing about the prevalence of these patterns on ordinary pages. "
           "The [original repository results](../headings/RESULTS.md) are a different study.", "",
           "## First use and prepared scans", "",
           "Cold compiles source and pays for first imports. Loaded gives every arm an existing "
           "re import but charges scanner and pattern compilation. Prepared compiles ahead of time "
           "and times eight complete scans of the same string, including the first invocation. "
           "Every observation runs in a fresh process. Startup, loading input and checking output "
           "are outside the clock. Repeated strings and shared system caches limit transfer.", "",
           "| Condition | Build | Complete | DL faster | Severe losses | Gate targets missed |",
           "| --- | --- | --- | --- | --- | --- |"]
    for mode in p.MODES:
        for data in records:
            sub = [r for r in rows if r["mode"] == mode and r["build"] == data["build"]]
            ok = [r for r in sub if r["primary"]]
            n = sum(median(r["primary"]) > 1 for r in ok)
            lost = sum(r["severe"] for r in ok)
            missed = sum(r["passed"] is False for r in sub)
            out.append(f"| {mode} | {data['runtime']['python']} | {len(ok)}/15 | {n} | {lost} | {missed} |")
    out += ["", "## Optional gate", "",
            f"The secondary gate verdict is **{p.verdict(rows)}**. The rule missed {unmet} cell targets. "
            "A pass requires median DL/Gate of at least 2 in every severe cell and at least 10/11 in "
            "every other cell. No severe loss leaves the check unevaluated. Any incomplete cell makes it inconclusive.",
            "", "Gate sends a page with no hash to DL. Otherwise it counts individual hashes and "
            "nonoverlapping triples of backticks or tildes in the first 4,096 characters. At a density "
            "of one count per 64 characters or greater it uses Reference. Cold and Loaded charge "
            "the decision and the selected implementation. Prepared keeps both ready and pays per decision. "
            "A short prefix can misrepresent a page. Inline syntax and long marker runs can inflate counts.",
            "", "## Case inventory", "",
            "| Case | Constructed workload | Repeats | UTF-8 bytes | Headings | Gate route |",
            "| --- | --- | --- | --- | --- | --- |"]
    for code in p.CASES:
        c = cases[code]
        title = " ".join(c["title"].split()).replace("|", r"\|")
        out.append(f"| [{code}](cases/{code}/case.json) | {title} | {c['repeats']} | "
                   f"{c['bytes']} | {c['headings']} | {c['route']} |")
    out += ["", "## Reading the detailed tables", "",
            "R means Reference and G means Gate. Durations are median microseconds per page. "
            "Prepared throughput uses payload size divided by that median. Each ratio is the median "
            "of six within-round time ratios. Above one favors the denominator. **Bold R/DL** marks "
            "a severe loss. The range and W/T/L refer to DL against Reference. A dash indicates an "
            "incomplete result. The [plan](PLAN.md) uses exact fractions before rounding."]
    for mode in p.MODES:
        for data in records:
            out.extend(result_table(data, mode, rows, cases))
    bad = [f"- {d['runtime']['python']} {r['case']} {r['mode']} round {r['round']} "
           f"{r['arm']} recorded {r['status']}." for d in records for r in d["rows"]
           if r["status"] in p.FAILURES]
    out += ["", "## Failures", ""]
    out += bad or ["All scheduled calls completed and matched the independent answers."]
    if bad:
        out += ["", "Rounds start at zero. Remaining calls for that arm, case, condition and "
                "build are marked stopped in the raw records."]
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--out", type=Path)
    group.add_argument("--check", type=Path)
    args = parser.parse_args()
    registration, _, _, _, runs = p.archive()
    raw = report(registration, runs).encode()
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw)
    elif args.check:
        p.need(raw == args.check.read_bytes(), "table mismatch")
        print("Verified", args.check.name)
    else:
        print(raw.decode(), end="")
