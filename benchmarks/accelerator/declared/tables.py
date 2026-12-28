"""Render the admission report or the full paired comparison."""
import argparse
from collections import defaultdict
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from math import exp, fsum, log
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d


def table(labels, rows):
    print("| " + " | ".join(labels) + " |")
    print("|" + "---|" * len(labels))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def status(row):
    return " ".join(row.get(k, "") for k in ("status", "stage", "reason")).strip()


def coverage(contracts, admission):
    declined, rows, issues = defaultdict(list), [], []
    eligible = claims = passed = total = unused = 0
    for code in d.CODES:
        offer = contracts[code]
        row = admission["slots"][code]
        if not offer["size"]:
            declined[offer["reason"]].append(code)
            continue
        ok = row["status"] == "eligible"
        eligible += ok
        claims += offer["octets"]
        passed += offer["octets"] and ok
        visits = extra = 0
        if "jobs" not in row:
            issues.append([code, "all", status(row), "—", "—", "—"])
        for job, result in row.get("jobs", {}).items():
            audit = result.get("domain")
            if audit:
                visits += audit["visits"]
                extra += audit["unused"]
                for why, (n, step, x) in audit["errors"].items():
                    issues.append([code, job, why, n, step, x])
            if result["status"] != "ok" and result["stage"] != "declaration":
                issues.append([code, job, status(result), "—", "—", "—"])
            elif result["status"] != "ok" and not audit["errors"]:
                issues.append([code, job, status(result), "—", "—", "—"])
        total += visits
        unused += extra
        rows.append([code, row.get("label", "—"), d.FAMILY[code], offer["size"],
                     "yes" if offer["octets"] else "—", visits, extra, row["status"]])
    print("# Declared integer lookups\n")
    print(f"**Admission** — {eligible}/{len(rows)} offers passed from {len(d.CODES)} reviews. "
          f"{passed}/{claims} offers claiming octet results passed all checks. "
          f"The sweep visited {total:,} frame/ID pairs, including {unused:,} with no request "
          "for that ID in that frame.\n")
    print("Both ordinary and adverse states were checked at both seeds. A pass covers the "
          "exercised frames. It cannot establish every future state or certify the remaining "
          "byte codes outside a declaration. A dash in the octet column means no such claim.\n")
    if issues:
        print("## Failed admission checks\n")
        print("Counts are per violation class. Witnesses give the first zero-based frame and ID. "
              "Range errors count positions. Evaluation errors count frame/ID pairs.\n")
        table(["Slot", "Job", "Issue", "Count", "Frame", "ID"], issues)
    print("## Declined ranges\n")
    print("Reasons come from the [declarations](contracts.json). These slots were not executed.\n")
    table(["Reason", "Count", "Slots"], [[r, len(v), ", ".join(v)] for r, v in sorted(declined.items())])
    print("## Offered ranges\n")
    table(["Slot", "Task", "Family", "Size", "Octet", "Visits", "Unused", "Status"], rows)
    print("[Plan](PLAN.md) · [Commands](README.md) · [Sources](sources.json) · [Admission](admission.json)\n")


def medians(row):
    values = []
    for digit in "012345":
        times = sorted(ns[order.index(digit)] for ns, order in zip(row["ns"][1:], row["order"][1:]))
        values.append(times[2]+times[3])
    return tuple(values)


def ms(t):
    return f"{t/2e6:.4f}"


def comparison(records, prior):
    versions = ("3.13", "3.15")
    accepted, issues = [], []
    for code in d.CODES:
        if prior["slots"][code]["status"] == "eligible":
            rows = [r["slots"][code] for r in records]
            if all(r["status"] == "ok" for r in rows):
                accepted.append(code)
            else:
                issues.append([code, *map(status, rows)])
    print("## Whole-stream comparison\n")
    print(f"**Paired** — {len(accepted)} applications, {4*len(accepted)} streams per build. "
          "A failed application on either build leaves both builds out of the timing summary. "
          "Setup below is in milliseconds, separate from complete stream calls. A native "
          "binding is compiled and loaded once per build. Each timed Table call constructs "
          "its own program and full lookup from the declared size.\n")
    setup = []
    for tag, rec in zip(versions, records):
        s = rec["setup"]
        setup.append([tag, *[f"{s[n]/1e6:.5f}" for n in ("build", "load", "portable")], s["size"]])
    table(["Build", "Compile ms", "Native bind ms", "Portable config ms", "Binary bytes"], setup)
    if issues:
        table(["Timing exclusion", *versions], issues)
    if not accepted:
        return
    print("Best uses the fastest of the other five medians per stream, including the "
          "specialist and native backend. It has hindsight and pays no selection cost. "
          "Above one favors Table. W–T–L uses exact median comparisons. Auto strategies, "
          "domain coverage, frequent edits and setup overhead can all affect the result.\n")
    scores, detail, family = [], [], []
    for tag, data in zip(versions, records):
        for kind in d.TRAFFIC:
            cases = []
            for code in accepted:
                for seed in d.SEEDS:
                    key = f"{seed}/{kind}"
                    values = medians(data["slots"][code]["jobs"][key])
                    best = min(values[:-1])
                    competitor = d.METHODS[values.index(best)]
                    cases.append((code, values+(best,)))
                    detail.append([tag, code, seed, kind, *map(ms, values),
                                   competitor, f"{best/values[5]:.3f}×"])
            for i, name in enumerate(d.METHODS[:5]+("Best",)):
                j = 6 if i == 5 else i
                rows = [t for _, t in cases]
                comparisons = [Fraction(v[j], v[5]) for v in rows]
                control = sum(v[j] for v in rows)
                tested = sum(v[5] for v in rows)
                gm = exp(fsum(map(log, comparisons))/len(rows))
                count = (sum(x > 1 for x in comparisons), comparisons.count(1),
                         sum(x < 1 for x in comparisons))
                scores.append([tag, kind, name, ms(control), ms(tested), f"{control/tested:.3f}×",
                               f"{gm:.3f}×", "–".join(map(str, count)),
                               f"{float(min(comparisons)):.3f}×"])
            for group in ("PLAIN", "WATCH", "RANK"):
                subset = [t for c, t in cases if d.FAMILY[c] == group]
                if subset:
                    ratio = sum(t[6] for t in subset)/sum(t[5] for t in subset)
                    family.append([tag, kind, group, len(subset), sum(t[6] > t[5] for t in subset),
                                   f"{ratio:.3f}×"])
    table(["Build", "Traffic", "Control", "Control ms", "Table ms", "Ratio of sums",
           "GM", "W–T–L", "Worst"], scores)
    table(["Build", "Traffic", "Family", "Jobs", "Table wins vs Best", "Best / Table sums"], family)
    print("## All paired streams\n")
    print("Each method column gives its median in milliseconds. The jobs use published "
          "applications with new generator seeds. The two builds and seeds reuse those designs. "
          "Short gaps may reflect ordinary timing noise. Raw records are available for "
          "[3.13](py313.json) and [3.15](py315.json).\n")
    table(["Build", "Slot", "Seed", "Traffic", *d.METHODS, "Best", "Best / Table"], detail)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=d.REPO)
    parser.add_argument("--contracts", type=Path, default=d.HERE/"contracts.json")
    parser.add_argument("--coverage", action="store_true")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    contracts, _, lock = d.source_lock(args.repo, args.contracts)
    prior = d.registered(lock, contracts)
    with redirect_stdout(StringIO()) as out:
        coverage(contracts, prior)
        if not args.coverage:
            records = [d.read(d.HERE/f"py{tag}.json") for tag in d.BUILDS]
            d.need([d.validate(r, lock, prior) for r in records] == list(d.BUILDS), "build pair")
            comparison(records, prior)
    content = out.getvalue().rstrip("\n") + "\n"
    if args.check:
        d.need(args.check.read_bytes() == content.encode("utf-8"), "stale report")
        print("report verified")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
