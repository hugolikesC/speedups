"""Portable summary of the finite-state scan trial."""
from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as q
from trial import e, t

draw = t.module(q.HERE, "../splices/tables.py")
table, compare, ratio, ms, total = draw.table, draw.compare, draw.ratio, draw.ms, draw.total


def records():
    result = {}
    for stage in ("test", "development"):
        metadata = set()
        for v in ("313", "315"):
            file = f"{stage}-{v}.json"
            record = q.verify(t.read(q.HERE/file))
            runtime = record["runtime"]
            t.need(record["stage"] == stage and
                   "".join(runtime["python"].split(".")[:2]) == v and
                   (runtime["os"], runtime["machine"]) == ("Darwin", "arm64"), file)
            metadata.add(t.fingerprint({k: {n: value for n, value in case.items()
                                          if n not in ("ns", "order")}
                                        for k, case in record["cases"].items()}))
            result[stage, v] = f"[{runtime['python']}]({file})", record["cases"], record["native"]
        t.need(len(metadata) == 1, "versions must see identical inputs and work")
    return result


def main():
    data = records()
    pick = q.fixed("test")["method"]
    controls = ("Direct", "Lift", "Control")
    print("# Automatic incremental scans after changes in length\n")
    print(f"[Selection](choice.json) fixed **{pick}** on development. Each of the eleven synthetic "
          "test applications has two seeds. Direct scans one native path after every change. "
          "Lift uses the earlier generic editor with automatically derived all-state summaries. "
          "Control is a handwritten application specialist on test and a mutable full-scan "
          "control on development. The same table compiler serves all general methods.\n")
    print("A run includes compiling the supplied table for each applicable engine, creating a "
          "new instance, answering every revision and releasing it. Returned answers stay live. "
          "Build and load the C module separately. Each clock is the median of eight balanced "
          "passes after one warmup on one arm64 Mac. Measurement and [replay](trial.py) must "
          "agree with independent complete Python walks on every state and score returned.\n")
    print("## Primary comparison and controls\n")
    print("The [plan](PLAN.md) specifies the geometric mean (GM) of paired Direct to selected "
          "ratios on the test streams. Sum is the ratio of summed stream medians. Numbers above "
          "one favor Method. Wins and losses are strict. Min and max are individual stream ratios.\n")
    columns = ["Group", "Python", "Method", "Baseline", "GM", "Sum", "Wins", "Losses", "Min", "Max"]
    table(columns, ([stage, runtime, *compare(cases, pick, base)]
                    for (stage, _), (runtime, cases, _) in data.items() for base in controls))
    for field, title in enumerate(("Complete runs", "Setup through first answer")):
        print(f"## {title}, sums of medians in ms\n")
        table(["Group", "Python", *q.METHODS],
              ([stage, runtime, *[ms(total(cases, name, field)) for name in q.METHODS]]
               for (stage, _), (runtime, cases, _) in data.items()))
    print("## All alternatives against the direct C scan\n")
    table(columns, ([stage, runtime, *compare(cases, name, "Direct")]
                    for (stage, _), (runtime, cases, _) in data.items() for name in q.METHODS[1:]))
    print("## Work counted outside timing\n")
    print("Each all-state scan handles the same byte sequence from all possible starting states. "
          "The bound charges one logical step for every state and byte plus one per byte on "
          "single-path walks. Actual work can be lower when paths coalesce. The bound excludes "
          "merges and all editor costs. A specialist bypasses the native interface.\n")
    for (stage, version), (runtime, cases, native) in data.items():
        if version != "313":
            continue
        print(f"### {stage.title()}\n")
        metrics = ("stepped_bytes", "scanned_bytes", "byte_state_upper_bound", "merge_calls")
        table(["Method", "Single-path bytes", "All-state bytes", "Logical step bound", "Merges"],
              ([name, *[f"{sum(row['work'][name][metric] for row in cases.values()):,}"
                        for metric in metrics]] for name in q.METHODS if name in
               next(iter(cases.values()))["work"]))
    print("## Every loss of the selected method\n")
    print("Each filled cell is the faster baseline's time divided by the selected time. "
          "An empty cell indicates no loss to that baseline.\n")
    losses = []
    for (stage, _), (runtime, cases, _) in data.items():
        for key, row in sorted(cases.items()):
            rr = [e.twice_median(row, base)/e.twice_median(row, pick) for base in controls]
            if min(rr) < 1:
                losses.append([stage, runtime, key, *[ratio(r) if r < 1 else "" for r in rr]])
    table(["Group", "Python", "Stream", *controls], losses)
    print("## Module preparation, one observation in ms per recording\n")
    table(["Group", "Python", "Build", "Load"],
          ([stage, runtime, f"{b['build_ns']/1e6:.3f}", f"{b['load_ns']/1e6:.3f}"]
           for (stage, _), (runtime, cases, b) in data.items()))
    for (stage, _), (runtime, cases, _) in data.items():
        print(f"## {stage.title()} on CPython {runtime}\n")
        table(["Stream", *q.METHODS, pick+" first", "Direct / "+pick],
              ([key, *[ms(e.twice_median(row, n)) for n in q.METHODS], ms(e.twice_median(row, pick, 1)),
                ratio(e.twice_median(row, "Direct")/e.twice_median(row, pick))]
               for key, row in sorted(cases.items())))
    print("See the [fixed sources](sources.json), [finite-state API](scanner/README.md) "
          "and [operation counters](C/README.md).")


if __name__ == "__main__":
    main()
