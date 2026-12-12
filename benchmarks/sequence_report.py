"""Generate tables for fixed-choice studies from the saved observations."""
from __future__ import annotations

import argparse
from statistics import median

import sequence_trials as trials


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def ms(n):
    return f"{n / 1e6:,.3f}"


def summarize(study, record, selected):
    rows = trials.statistics(study, record)
    candidates = trials.CANDIDATES
    totals = {p: sum(r[p] for r in rows.values()) for p in [*study.DIRECT, *candidates]}
    direct = {k: min(r[p] for p in study.DIRECT) for k, r in rows.items()}
    best = {k: min(r[p] for p in candidates) for k, r in rows.items()}
    fixed = min(candidates, key=lambda p: totals[p])
    s = totals[selected]
    wins = sum(rows[k][selected] < v for k, v in direct.items())
    top = sum(rows[k][selected] == v for k, v in best.items())
    return dict(rows=rows, direct=direct, best=best, fixed=fixed, totals=totals,
                n=len(rows), selected=s, direct_total=sum(direct.values()),
                best_total=sum(best.values()), wins=wins, top=top,
                winA=sum(r[selected] < r["A"] for r in rows.values()))


def load(study, versions):
    root = study.HERE
    selected = trials.locked(study)["selected"]
    records = {}
    for path in ["development.json", *(f"test-{v}.json" for v in versions)]:
        record = trials.verify(study, trials.read(root / path))
        stage = "development" if path.startswith("dev") else "test"
        trials.need(record["stage"] == stage and record["implementation"] == "CPython", path)
        if stage == "test":
            trials.need(record["python"].startswith("3." + path[6:8] + "."), path)
        label = stage + " " + record["python"]
        records[path] = label, record, summarize(study, record, selected)
    test = [r for label, r, stats in records.values() if r["stage"] == "test"]
    for other in test[1:]:
        trials.need(set(other["cases"]) == set(test[0]["cases"]), "changed case IDs")
        for k, case in other["cases"].items():
            for field in ("input_sha256", "output_sha256"):
                trials.need(case["info"][field] == test[0]["cases"][k]["info"][field],
                            (field, k, "interpreter-dependent data"))
    return selected, records


def render(study, selected, records):
    nested = "Memo" in study.DIRECT
    graph = "Full" in study.DIRECT
    title = "Computing after edits" if graph else "Complete JSON after edits"
    if nested:
        title = "Nested requests after edits"
    count = 8 * study.BLOCKS
    print(f"# {title} with one fixed choice\n")
    print(f'The [development recording](development.json) selected **{selected}**. '
          f'All test runs kept this [choice](choice.json). The [plan](PLAN.md) fixes the '
          f'comparison and the split. Each number below uses the median of {count} '
          'measured whole streams, excluding one warm pass. Setup of a new instance, '
          'every response and release of the instance are included. All times are ms.\n')
    print("## Sums of stream medians\n")
    print("Direct takes the faster full computation separately for each stream. "
          "Fixed picks one of A to F with hindsight for this recording. Oracle picks "
          "the best of A to F separately per stream. A ratio below 1 is a loss "
          "for the selected method.\n")
    totals, wins = [], []
    for file, (label, _, s) in records.items():
        key = f"[{label}]({file})"
        chosen = s["selected"]
        fixed = s["fixed"]
        totals.append([key, ms(s["direct_total"]), ms(s["totals"]["A"]), ms(chosen),
                       fixed + " " + ms(s["totals"][fixed]), ms(s["best_total"]),
                       f'{s["direct_total"]/chosen:.3f}×', f'{s["totals"]["A"]/chosen:.3f}×'])
        wins.append([key, s["n"], s["wins"], s["winA"], s["top"]])
    table(["Split and Python", "Direct", "A", selected, "Fixed", "Oracle",
           "Direct / " + selected, "A / " + selected], totals)
    print(f"## Streams won by {selected}\n")
    print("Faster means strictly lower median. The last column includes ties. "
          "The same application and seed occur on multiple interpreters.\n")
    table(["Split and Python", "Streams", "Faster than direct", "Faster than A", "Best of A–F"], wins)
    print("## Per-stream medians\n")
    print("Each stream name links to its generator and description. The timing files above "
          "contain the complete order, raw clocks and fingerprints. These comparisons "
          "share a host and application families.\n")
    methods = [*study.DIRECT, *trials.CANDIDATES]
    for label, data, s in records.values():
        print(f"### {label.capitalize()}\n")
        rows = []
        for k in sorted(s["rows"]):
            group, case, seed = k.split("/")
            values = s["rows"][k]
            best = min(trials.CANDIDATES, key=values.get)
            rows.append([f"[{case}]({group}/README.md) {seed}", *(ms(values[p]) for p in methods),
                         best, f'{s["direct"][k]/values[selected]:.2f}×'])
        table(["Case and seed", *methods, "Fastest candidate", "Direct / " + selected], rows)
    print("## Primary test cases\n")
    _, data, s = records["test-313.json"]
    rows = []
    for name in sorted(data["cases"]):
        item = data["cases"][name]["info"]
        if nested:
            calls = item["calls"]
            cols = [item[k] for k in ("inputs", "questions", "frames", "writes", "requests")]
            cols += [calls[p] for p in dict.fromkeys(("Memo", "A", selected))]
        elif graph:
            calls = item["calls"]
            cols = [item[k] for k in ("inputs", "nodes", "targets", "frames", "writes")]
            cols += [calls[p] for p in ("Full", "Reachable", "A", selected)]
        else:
            cols = [item[k] for k in ("frames", "rows", "reused_rows", "duplicate_ids",
                                      "identical_frames", "bytes")]
        rows.append([name, *(f"{n:,}" for n in cols)])
    if nested:
        print("Requests count all answers in order, including duplicates. Writes include "
              "unchanged assignments. The two direct methods always made the same number "
              "of calls. Counts come from separate replays.\n")
        headers = ["Case", "Inputs", "Questions", "Frames", "Writes", "Requests",
                   *(name + " calls" for name in dict.fromkeys(("Memo", "A", selected)))]
    elif graph:
        print("Callback counts come from separate instrumented replays. Writes include "
              "assignments that leave the value unchanged.\n")
        headers = ["Case", "Inputs", "Nodes", "Targets", "Frames", "Writes",
                   "Full calls", "Reachable calls", "A calls", selected + " calls"]
    else:
        print("Row reuse requires the same name and version as in the preceding frame. "
              "Duplicate IDs counts names beyond the first use of each version per frame. "
              "Equal frames ignore insertion order.\n")
        headers = ["Case", "Frames", "Rows", "Row reuse", "Duplicate IDs", "Equal frames", "Bytes"]
    table(headers, rows)


def main(study, versions):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    selected, records = load(study, versions)
    if args.check:
        print(f"Checked {len(records)} recordings and locked selection {selected}.")
    else:
        render(study, selected, records)
