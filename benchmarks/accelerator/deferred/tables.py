"""Validate the paired records, apply the predeclared rule and render Markdown."""
import argparse
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d


def median(row):
    """Doubled medians in Direct, Checked, Eager, Deferred order."""
    result = []
    for digit in "0123":
        ns = sorted(readings[order.index(digit)] for order, readings in
                    zip(row["order"][1:], row["ns"][1:]))
        result.append(ns[1]+ns[2])
    return tuple(result)


def detail(row):
    return " ".join(row.get(key, "") for key in ("status", "stage", "reason")).strip()


def paired(records):
    valid, issues = {}, []
    for code in d.SLOTS:
        rows = [data["entries"][code] for data in records]
        if any(x["status"] != "ok" for x in rows):
            issues.append([code, *map(detail, rows)])
        elif d.logical(rows[0]) != d.logical(rows[1]):
            issues.append([code, "different work evidence", "different work evidence"])
        else:
            for kind, cap in d.jobs(code):
                valid[code, kind, cap] = tuple(r["jobs"][f"{kind}/{cap}"] for r in rows)
    return valid, issues


def decisions(results):
    complete = set(results) == {(c, t, b) for c in d.SLOTS for t, b in d.jobs(c)}
    tests = []
    for i in range(2):
        all_times = {k: v[i] for k, v in results.items()}
        primary = {k: t for k, t in all_times.items() if k[2] == d.BASE_CAP}
        ordinary = [t for k, t in primary.items() if k[1] == "ordinary"]
        adverse = [t for k, t in primary.items() if k[1] == "adverse"]
        normal = 100*sum(t[3] for t in ordinary) <= 95*sum(t[2] for t in ordinary)
        churn = sum(t[3] for t in adverse) <= sum(t[2] for t in adverse)
        wins = sum(t[3] < t[2] for t in primary.values())
        worst = max((Fraction(t[3], t[2]) for t in all_times.values()), default=None)
        passed = bool(complete and normal and churn and 2*wins > len(primary) and worst <= 2)
        tests.append((normal, churn, wins, worst, passed))
    return all(t[-1] for t in tests), tests


def table(columns, rows):
    print("| " + " | ".join(columns) + " |")
    print("|" + "---|"*len(columns))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def ms(t):
    return f"{t/2e6:.4f}"


def factor(x):
    return f"{float(x):.3f}×"


def report(repo):
    lock = d.locked(d.archive(repo))
    prior = d.registered(lock)
    data = [d.read(d.HERE/f"py{tag}.json") for tag in d.BUILDS]
    d.need([d.validate(x, lock, prior) for x in data] == list(d.BUILDS), "build pair")
    pairs, issues = paired(data)
    results = {key: tuple(map(median, values)) for key, values in pairs.items()}
    adopt, gates = decisions(results)
    versions = ("3.13", "3.15")
    print("# Delayed admission for checked integer streams\n")
    verdict = "Adopt Deferred under the stated rule" if adopt else "Keep the current default"
    print(f"**Decision** — {verdict}. {len(d.SLOTS)-len(issues)}/18 applications and "
          f"{len(results)}/42 jobs have matching complete evidence on both builds.\n")
    print("The [plan](PLAN.md) requires complete evidence, at least 5% less cumulative ordinary "
          "time, no cumulative adverse slowdown and a strict majority of normal-budget wins "
          "on each build. No single job may take over twice Eager’s time. The decision uses "
          "unrounded values. The maximum column is Deferred time divided by Eager time.\n")
    yn = lambda b: "yes" if b else "no"
    gate_rows = []
    for version, (normal, churn, wins, worst, passed) in zip(versions, gates):
        gate_rows.append([version, yn(normal) if not issues else "incomplete",
                          yn(churn) if not issues else "incomplete", wins,
                          factor(worst) if worst else "—", yn(passed)])
    table(["Build", "Ordinary", "Adverse", "Strict wins", "Maximum", "All conditions"], gate_rows)
    if issues:
        table(["Excluded slot", *versions], issues)
    print("## Normal budget, 4,096 entries\n")
    print("Times in milliseconds sum full-stream medians. Direct is the plain Python control. "
          "Checked is the released zero-budget policy. Eager and Deferred use auto. "
          "E/D divides Eager time by Deferred time, so above one favors Deferred. "
          "W–T–L compares Deferred with Eager.\n")
    if not pairs:
        return
    costs = []
    for family in ("All", *d.FAMILIES):
        for kind, cap in d.PRIMARY:
            for i, version in enumerate(versions):
                subset = [v[i] for (code, profile, c), v in results.items() if profile == kind
                          and c == cap and family in ("All", d.FAMILY[code])]
                if not subset:
                    continue
                totals = list(map(sum, zip(*subset)))
                wtl = [sum(t[3] < t[2] for t in subset), sum(t[3] == t[2] for t in subset),
                       sum(t[3] > t[2] for t in subset)]
                costs.append([family, kind, version, *map(ms, totals), factor(totals[2]/totals[3]),
                              "–".join(map(str, wtl))])
    table(["Family", "Traffic", "Build", *d.METHODS, "E/D", "W–T–L"], costs)
    print("## Work outside the timer\n")
    print("Totals count actual score and post calls, in that order. Counts matched on both builds. "
          "Direct and Checked evaluate every input position.\n")
    groups = []
    for kind, cap in (*d.PRIMARY, ("ordinary", 16), ("adverse", 1)):
        selected = [v[0]["work"] for (c, p, n), v in pairs.items() if p == kind and n == cap]
        if selected:
            groups.append([kind, cap, sum(r["Direct"]["score"] for r in selected)] +
                          [" / ".join(f"{sum(r[arm][key] for r in selected):,}" for key in ("score", "post"))
                           for arm in d.METHODS[2:]])
    table(["Traffic", "Capacity", "Positions", "Eager", "Deferred"], groups)
    for pressure in (True, False):
        print("## Pressure repeats\n" if pressure else "## All primary streams\n")
        if pressure:
            print("Each repeat uses the identical payload as its normal-budget case. "
                  "These jobs count for the maximum slowdown test only. "
                  "All individual method columns below show full-stream median milliseconds.\n")
        rows = []
        for (code, kind, cap), measured in results.items():
            if (cap != d.BASE_CAP) != pressure:
                continue
            label = prior["entries"][code]["label"]
            for version, times in zip(versions, measured):
                rows.append([code, label, kind, cap, version, *map(ms, times), factor(times[2]/times[3])])
        if rows:
            table(["Slot", "Application", "Traffic", "Cap", "Build", *d.METHODS, "E/D"], rows)
    print(f"Source revision `{d.PIN}` and seed {d.SEED}. These are fixed published applications "
          "on a fresh draw. The candidate changes ranking and post caching as well as admission. "
          "The comparison cannot isolate their individual effects or predict arbitrary programs. "
          "Small differences can reflect timing noise.\n")
    print("[Reproduce](README.md) · [Source lock](sources.json) · [Admission](admission.json) · "
          "[3.13](py313.json) · [3.15](py315.json)")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=d.REPO)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args(argv)
    if args.check:
        with redirect_stdout(StringIO()) as stream:
            report(args.repo)
        d.need(stream.getvalue().encode("utf-8") == args.check.read_bytes(), "stale report")
        print("report verified")
    else:
        report(args.repo)


if __name__ == "__main__":
    main()
