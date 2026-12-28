"""Render the complete paired comparison, including exclusions and losses."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from math import exp, fsum, log
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d


def median(job):
    """Twice each median, excluding row zero and preserving method identity."""
    times = []
    for digit in "0123":
        ordered = sorted(row[seq.index(digit)]
                         for seq, row in zip(job["order"][1:], job["ns"][1:]))
        times.append(ordered[1]+ordered[2])
    return times


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|"*len(head))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def detail(row):
    return " ".join(row.get(k, "") for k in ("status", "stage", "reason")).strip()


def evidence():
    lock = d.locked()
    gates = d.admissions(lock)
    observations = [d.read(d.HERE/f"py{tag}.json") for tag in d.BUILDS]
    for rec, tag in zip(observations, d.BUILDS):
        d.need(d.validate(rec, lock, gates) == tag and rec["batch"] == "1/1", "paired records")
    d.need(set(observations[0]["parts"]) == set(observations[1]["parts"]), "unequal partitions")
    counts, issues, labels, paired = Counter(), [], {}, {}
    for code in d.CODES:
        gate = d.admitted(gates, code)
        counts[gate["status"]] += 1
        if gate["status"] != "ok":
            issues.append([code, "admission "+gate["status"], *[detail(g["rows"][code]) for g in gates]])
            continue
        labels[code] = gate["label"]
        results = [o["rows"][code] for o in observations]
        for profile in d.PROFILES:
            jobs = [r["jobs"][profile] if r["status"] == "tested" else r for r in results]
            if any(job["status"] != "ok" for job in jobs):
                issues.append([code, profile, *map(detail, jobs)])
            elif d.wire(dict(jobs[0], ns=[])) != d.wire(dict(jobs[1], ns=[])):
                issues.append([code, profile, "inconsistent metadata", "inconsistent metadata"])
            else:
                paired[code, profile] = [median(job) for job in jobs]
    return counts, issues, labels, paired


def ratio(times, control=0):
    return Fraction(times[control], times[1])


def gm(rows, control):
    return f"{exp(fsum(log(ratio(row, control)) for row in rows)/len(rows)):.3f}×"


def report():
    counts, issues, labels, pairs = evidence()
    print("# Combined Accelerator examples\n")
    print("These are purpose-built integration examples. Authors knew the public API, wrote both "
          "paths and designed their inputs. The new seed changes their data. The collection does "
          "not represent a random sample of applications.\n")
    print(f"**Admission** {counts['ok']}/{len(d.CODES)} passed both builds with matching evidence. "
          f"{counts['blocked']} were missing, excluded or failed a check. "
          f"{counts['disagree']} disagreed across builds. "
          f"{len(pairs)}/{2*len(d.CODES)} paired streams have matching fresh input and answer "
          "evidence and complete timings. Each summary uses only those paired streams.\n")
    print("Python is the author's plain solution. Auto uses a new default engine. Reuse and "
          "Policy request forced reuse and direct execution on that same integration. "
          "Explicit indexes may still remain active under either policy. Times cover setup, "
          "every frame, complete answers and synchronous teardown.\n")
    print("## Full-stream costs\n")
    print("Totals sum each stream's median in milliseconds. Ratios compare the named median "
          "with Auto on the same stream, then take the geometric mean. Above one favors Auto. "
          "Wins, ties and losses compare unrounded Auto with Python.\n")
    if pairs:
        costs, outcomes, limits = [], [], []
        for profile in d.PROFILES:
            group = {c: r for (c, key), r in pairs.items() if key == profile}
            if not group:
                continue
            both = sum(all(ratio(t) > 1 for t in v) for v in group.values())
            lost = sum(all(ratio(t) < 1 for t in v) for v in group.values())
            outcomes.append([profile, len(group), both, lost, len(group)-both-lost])
            for i, version in enumerate(("3.13", "3.15")):
                rows = [v[i] for v in group.values()]
                totals = [f"{sum(t[j] for t in rows)/2e6:.3f}" for j in range(4)]
                results = [ratio(t) for t in rows]
                scores = f"{sum(r > 1 for r in results)}–{results.count(1)}–{sum(r < 1 for r in results)}"
                costs.append([profile, version, *totals, *[gm(rows, k) for k in (0, 2, 3)], scores])
                extremes = [(ratio(t[i]), c) for c, t in group.items()]
                lo, hi = min(extremes), max(extremes)
                limits.append([profile, version, lo[1], f"{float(lo[0]):.3f}×",
                               hi[1], f"{float(hi[0]):.3f}×"])
        table(["Load", "Build", *[name+" ms" for name in d.ARMS],
               "Python / Auto", "Reuse / Auto", "Policy / Auto", "W–T–L"], costs)
        table(["Load", "Pairs", "Auto wins both", "Python wins both", "Split or tied"], outcomes)
        table(["Load", "Build", "Lowest", "Python / Auto", "Highest", "Python / Auto"], limits)
    print("## Per-example Python / Auto\n")
    print("Cells show 3.13 / 3.15. Values round only for display. A dash means no paired "
          "comparison. Small differences may reflect ordinary measurement noise.\n")
    if labels:
        rows = []
        for code, label in labels.items():
            cells = []
            for profile in d.PROFILES:
                cells.append(" / ".join(f"{float(ratio(t)):.3f}×"
                                       for t in pairs.get((code, profile), ())) or "—")
            rows.append([f"[{code}]({code}/example.py)", label, *cells])
        table(["Slot", "Task", "Local", "Turnover"], rows)
    if issues:
        print("## Exclusions and incomplete evidence\n")
        table(["Slot", "Stage", "3.13", "3.15"], issues)
    print("A match shows agreement with the authored reference on these inputs. Verification "
          "does not prove domain correctness. Look at turnover and absolute costs before "
          "adopting a combination. Module imports, input generation and verification are separate "
          "from these warmed-process calls.\n")
    print("[Plan](PLAN.md) · [Commands](README.md) · " +
          " · ".join(f"[{name}]({name}.json)" for name in
                     ("sources", "admit313", "admit315", "py313", "py315")))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    if args.check:
        with redirect_stdout(StringIO()) as output:
            report()
        d.need(output.getvalue().encode("utf-8") == args.check.read_bytes(), "different report")
        print("report verified")
    else:
        report()


if __name__ == "__main__":
    main()
