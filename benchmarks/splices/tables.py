"""Render the splice trial from portable, verified source records."""
from __future__ import annotations

from pathlib import Path
import sys
from statistics import geometric_mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as q
from trial import e, t


def table(labels, rows):
    print("| " + " | ".join(labels) + " |")
    print("|" + "---|" * len(labels))
    for row in rows:
        t.need(len(row) == len(labels), "columns")
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def ms(value):
    return f"{value / 2e6:.3f}"


def ratio(value):
    return f"{value:.3f}×"


def total(cases, name, field=0):
    return sum(e.twice_median(row, name, field) for row in cases.values())


def pairs(cases, name, base):
    return [e.twice_median(row, base) / e.twice_median(row, name) for row in cases.values()]


def compare(cases, name, base):
    ratios = pairs(cases, name, base)
    return [name, base, ratio(geometric_mean(ratios)),
            ratio(total(cases, base) / total(cases, name)), sum(r > 1 for r in ratios),
            sum(r < 1 for r in ratios), ratio(min(ratios)), ratio(max(ratios))]


def records():
    rows = {}
    for group in ("test", "project", "development"):
        checks = set()
        for version in ("313", "315"):
            file = f"{group}-{version}.json"
            record = q.verify(t.read(q.HERE / file))
            runtime = record["runtime"]
            t.need(record["stage"] == group and
                   "".join(runtime["python"].split(".")[:2]) == version and
                   (runtime["os"], runtime["machine"]) == ("Darwin", "arm64"), "record group")
            cases = record["cases"]
            checks.add(t.fingerprint({k: {n: case[n] for n in ("detail", "input", "output", "work")}
                                      for k, case in cases.items()}))
            rows[group, version] = (f"[{runtime['python']}]({file})", cases)
        t.need(len(checks) == 1, group + " common streams and work")
    return rows


def main():
    data = records()
    selected = q.fixed("test")["method"]
    print("# Whole-document answers after variable-length edits\n")
    print(f"The [choice](choice.json) fixed **{selected}** on the twelve development streams. "
          "Test contains eleven new synthetic applications with two seeds each. "
          "Project replays two [public file histories](project/README.md). "
          "Control is Mutable on development and a handwritten specialist elsewhere. "
          "Whole scans a complete byte string. Blocks maintains 4 KiB pieces and recombines their summaries.\n")
    print("Each run starts with a new editor, keeps the first and all later replies, "
          "and releases the editor before the clock stops. The first reply includes construction. "
          "Use one warmup and eight balanced passes on one arm64 Mac. "
          "The [driver](trial.py) checks every answer against a direct scan outside timing. "
          "These tables use medians within streams and report milliseconds.\n")
    print("## Primary comparison and additional controls\n")
    print("A ratio above one favors Method. GM gives equal weight to each stream by taking the "
          "geometric mean of its paired baseline-to-method ratios. Sum divides sums of medians. "
          "Strict wins and losses use unrounded integer comparisons. Min and max are stream ratios. "
          "The primary comparison in the [plan](PLAN.md) is the test GM against Whole.\n")
    table(["Group", "Python", "Method", "Baseline", "GM", "Sum", "Wins", "Losses", "Min", "Max"],
          ([group, v, *compare(rows, selected, base)] for (group, version), (v, rows) in data.items()
           for base in ("Whole", "Blocks", "Control")))
    for index, title in enumerate(("Complete runs", "Setup through the first answer")):
        print(f"## {title}, sums of medians in ms\n")
        table(["Group", "Python", *q.METHODS],
              ([group, v, *[ms(total(rows, m, index)) for m in q.METHODS]]
               for (group, version), (v, rows) in data.items()))
    print("## Candidate comparisons with Whole\n")
    table(["Group", "Python", "Method", "Baseline", "GM", "Sum", "Wins", "Losses", "Min", "Max"],
          ([group, v, *compare(rows, name, "Whole")] for (group, version), (v, rows) in data.items()
           for name in ("Blocks", *e.DESIGNS, "Control")))
    print("## Work outside timing\n")
    print("Both interpreters agreed on the input and answer digests and on the counts. "
          "A byte counts each time it is passed to scan. Specialists can bypass both callbacks. "
          "The table excludes byte copying, comparison, allocation and all other algorithm work.\n")
    for label, unit in (("scanned_bytes", "Bytes passed to scan"), ("merge_calls", "Calls to merge")):
        print(f"### {unit}\n")
        table(["Group", "Replies", *q.METHODS],
              ([group, f"{sum(row['detail']['edits'] + 1 for row in rows.values()):,}",
                *[f"{sum(row['work'][name][label] for row in rows.values()):,}" for name in q.METHODS]]
               for (group, version), (_, rows) in data.items() if version == "313"))
    print("## Every loss for the selected editor\n")
    print("The columns list all baselines that took less time on that stream and their ratios. "
          "A blank cell means no strict loss. The development control scans a mutable buffer after copying it to bytes.\n")
    bases = ("Whole", "Blocks", "Control")
    losses = []
    for (group, version), (v, rows) in data.items():
        for key, row in sorted(rows.items()):
            values = [e.twice_median(row, m) / e.twice_median(row, selected) for m in bases]
            if min(values) < 1:
                losses.append([group, v, key, *[ratio(r) if r < 1 else "" for r in values]])
    table(["Group", "Python", "Stream", *bases], losses)
    for (group, version), (v, rows) in data.items():
        print(f"## {group.title()} on CPython {v}\n")
        table(["Stream", *q.METHODS, selected + " first", "Whole / " + selected],
              ([key, *[ms(e.twice_median(row, name)) for name in q.METHODS],
                ms(e.twice_median(row, selected, 1)),
                ratio(e.twice_median(row, "Whole") / e.twice_median(row, selected))]
               for key, row in sorted(rows.items())))
    print("See the [source identities](sources.json), [work accounting](C/README.md) and "
          "[replay steps](README.md). No table can establish behavior on another machine.")


if __name__ == "__main__":
    main()
