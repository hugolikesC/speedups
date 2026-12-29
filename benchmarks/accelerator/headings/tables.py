"""Regenerate both reports entirely from the locked local archive."""
import argparse
from fractions import Fraction
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p


def ratio(x):
    return f"{float(x):.5f}"


def elapsed(ns):
    value = median(map(Fraction, ns))
    return str(int(value)) if value.denominator == 1 else f"{float(value):.1f}"


def summary(data, arm, rank):
    entries = [r for r in data["rows"] if r["arm"] == arm]
    ok = sum(r["status"] == "ok" for r in entries)
    values = [arm, rank, f"{ok}/{len(entries)}"]
    if ok == len(entries):
        ns = p.samples(data, arm)
        values.extend((elapsed(ns), f"{min(ns)}–{max(ns)}"))
    else:
        values.extend(("—", "—"))
    pairs = p.paired(data, arm) if arm != p.REF else []
    if pairs:
        wins = sum(x > 1 for x in pairs)
        ties = pairs.count(1)
        values.extend((ratio(median(pairs)), ratio(min(pairs))+"–"+ratio(max(pairs)),
                       f"{wins}/{ties}/{len(pairs)-wins-ties}"))
    else:
        values.extend(("—", "—", "—"))
    return "| " + " | ".join(values) + " |"


def report(stage, lock, probes, dev, choice, confirm):
    finalist = choice["winner"]
    case = lock["cases"][stage]
    rank = {c: str(i) for i, c in enumerate(choice["ranking"], 1)}
    if stage == "dev":
        arms, rows = p.ARMS, dev
        lines = ["# Development results for the heading scanner", "",
                 ("**" + finalist + "** ranks first and is the only choice for confirmation."
                  if finalist else "No entry qualified for confirmation."), "",
                 "The ranking maximizes the lower of the two build medians. Ties use the other "
                 "median and then alphabetical order. Selection uses exact ratios. "
                 "These are exploratory results on the selection panel."]
    else:
        p.need(finalist and confirm, "no frozen choice to confirm")
        arms, rows = (p.REF, finalist), confirm
        comparisons = [p.paired(record, finalist) for record in rows]
        if not all(comparisons):
            verdict = "Inconclusive because a required observation failed."
        elif all(median(r) > 1 for r in comparisons):
            verdict = "Both paired medians exceed one on the held-out pages."
        else:
            verdict = "The held-out results did not meet the two-build gain criterion."
        lines = ["# Held-out results for the heading scanner", "",
                 f"**{finalist}** was the only [development choice](DEVELOPMENT.md). " + verdict]
    lines += ["", f"Each fresh process indexed {case['pages']:,} pages covering "
              f"{case['bytes']:,} UTF-8 bytes and {case['headings']:,} headings. "
              f"{case['empty']:,} pages have no headings. The clock includes source compilation, "
              "first imports, regex setup, scanning and the ordered result. Interpreter startup, "
              "input loading and validation are outside the clock.", "",
              "For each round, divide Reference time by the entry time. Above one favors the entry. "
              "W/T/L counts wins, ties and losses before rounding. The range spans all completed "
              "rounds for a complete arm. Ranks come from development. A dash marks an unavailable "
              "or inapplicable comparison. See the [plan](PLAN.md) and [guide](README.md)."]
    for data in rows:
        lines += ["", "## CPython " + data["runtime"]["python"], "",
                  "| Arm | Rank | Complete | Median ns | Range ns | Paired median | Ratio range | W/T/L |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        lines += [summary(data, arm, rank.get(arm, "—")) for arm in arms]
    lines += ["", "## Qualification and failed calls", ""]
    problems = []
    for rec in probes + rows:
        for item in rec["rows"]:
            if item["status"] in p.ERRORS:
                duration = "" if item["ns"] is None else f" ({item['ns']} ns)"
                problems.append(f"- {rec['runtime']['python']} {rec['stage']} round "
                                f"{item['round']}, {item['arm']} recorded {item['status']}{duration}.")
    lines += problems or ["Every arm passed both synthetic probe runs and all scheduled calls in this stage."]
    if problems:
        lines += ["", "Rounds start at zero. A failed probe excludes the arm on both builds. "
                  "A failed measurement stops that arm on its build for this stage. "
                  "The archive retains the skipped positions."]
    lines += ["", "These measurements cover a fixed repository on one arm64 Mac. The split "
              "prevents identical page contents from crossing panels, but documents can still "
              "share templates. The results do not predict a gain on other repositories.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("dev", "confirm"))
    paths = parser.add_mutually_exclusive_group()
    paths.add_argument("--out", type=Path)
    paths.add_argument("--check", type=Path)
    args = parser.parse_args()
    text = report(args.stage, *p.archive("select" if args.stage == "dev" else "confirm"))
    if args.out:
        with args.out.open("xb") as f:
            f.write(text.encode())
    elif args.check:
        p.need(args.check.read_bytes() == text.encode(), "report differs from archive")
        print("Verified", args.check.name)
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
