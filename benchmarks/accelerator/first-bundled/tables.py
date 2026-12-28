"""Recompute bundled-map comparisons from two validated raw observation files."""
import argparse
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need

CONTROLS = (*p.METHODS[:-1], "Best")
SUMMARY = ("Jobs|Control ns|Bundled ns|Ratio|W/T/L|Median control ns|Median Bundled ns|"
           "Median ratio|Median W/T/L")


def grid(head, rows):
    labels = head.split("|")
    yield "| " + " | ".join(labels) + " |"
    yield "| " + " | ".join(["---"] * len(labels)) + " |"
    for row in rows:
        need(len(labels) == len(row), "table width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def observations(record, kept):
    for code in kept:
        for index, row in enumerate(record["entries"][code]["rows"]):
            values = dict(zip(row["order"], row["ns"], strict=True))
            values["Best"] = min(values[k] for k in p.METHODS[:-1])
            yield code, index, values


def totals(pairs):
    left = sum(a for a, _ in pairs)
    right = sum(b for _, b in pairs)
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    return [left, right, f"{left/right:.5f}", f"{wins}/{ties}/{len(pairs)-wins-ties}"]


def summary(rows, control):
    groups = defaultdict(list)
    pairs = []
    for code, index, values in rows:
        job = p.JOBS[index]
        pair = values[control], values["Bundled"]
        groups[code, job["size"], job["shape"]].append(pair)
        pairs.append(pair)
    medians = []
    for group in groups.values():
        need(len(group) == len(p.SEEDS) == 5, "incomplete seed group")
        medians.append(tuple(sorted(column)[2] for column in zip(*group)))
    return [len(pairs), *totals(pairs), *totals(medians)]


def lost(rows, control):
    slower = [(code, index, times[control], times["Bundled"])
              for code, index, times in rows if times[control] < times["Bundled"]]
    if not slower:
        yield ["None", *["—"]*8]
        return
    for name, key in (("Factor", lambda v: Fraction(v[3], v[2])),
                      ("Extra ns", lambda v: v[3]-v[2])):
        code, index, a, b = max(slower, key=key)
        job = p.JOBS[index]
        yield [name, code, index, job["size"], job["shape"], a, b, b-a, f"{b/a:.5f}"]


def groups(panels, fields):
    for label, condition in fields:
        for tag, rows in panels:
            part = [row for row in rows if condition(row[0], p.JOBS[row[1]])]
            if part:
                for control in CONTROLS:
                    yield [label, tag, control, *summary(part, control)]


def first_seed(panels):
    for tag, rows in panels:
        for control in CONTROLS:
            pairs = [(t[control], t["Bundled"]) for _, i, t in rows
                     if p.JOBS[i]["seed"] == p.SEEDS[0]]
            yield [tag, control, len(pairs), *totals(pairs)]


def applications(panels, kept):
    for code in kept:
        for tag, rows in panels:
            selected = [times for c, _, times in rows if c == code]
            sums = [sum(t[m] for t in selected) for m in (*CONTROLS, "Bundled")]
            observed = totals([(t["Direct"], t["Bundled"]) for t in selected])
            yield [code, tag, p.KIND[code], *sums, *observed[2:]]


def details(panels, code, kept):
    need(code in kept, "select an eligible slot")
    yield "# First-batch observations for " + code
    yield ""
    yield "Each column gives one first call in nanoseconds. Best takes the fastest alternative."
    yield ""
    yield from grid("ID|Python|Seed|Size|Shape|Distinct|Direct|Keys|Author|Portable|Best|Bundled", (
        [i, tag, p.JOBS[i]["seed"], p.JOBS[i]["size"], p.JOBS[i]["shape"], p.JOBS[i]["unique"],
         *(times[method] for method in (*CONTROLS, "Bundled"))]
        for tag, rows in panels for c, i, times in rows if c == code))


def report(records, pin, jobs=None):
    kept, failed = p.pair(records, pin)
    panels = [(r["runtime"]["python"], list(observations(r, kept))) for r in records]
    if jobs:
        yield from details(panels, jobs, kept)
        return
    yield "# The first batch after imports"
    yield ""
    yield (f"{len(kept)} of 99 applications completed all five methods on both CPython builds. "
           f"Each qualified application contributes {len(p.JOBS)} different batches on each build. "
           "The [registered plan](PLAN.md) separates this question from installing a wheel, "
           "launching Python or loading the native library.")
    yield ""
    yield (f"**{len(failed)} applications excluded.** Any failed registration, changed batch or "
           "unsuccessful method removes that slot from both builds. All raw outcomes remain in the "
           "records. Job IDs count from zero within each slot.")
    yield ""
    if failed:
        yield from grid("Slot|Problems", ([k, ", ".join(v)] for k, v in failed.items()))
    if not kept:
        yield "No complete applications remain."
        yield ""
        return
    yield "## Primary comparison with Direct"
    yield ""
    yield ("Times are sums of unrounded nanoseconds. Ratio divides the control sum by the Bundled "
           "sum. **Above one favors Bundled.** W/T/L counts faster, tied and slower Bundled calls "
           "before rounding. Each call includes method lookup and the full ordered output. "
           "Large batches and expensive transformations can dominate these sums.")
    yield ""
    yield ("The last four columns first take each method's median across five different seeded "
           "batches per application, length and shape. They then sum and count those paired "
           "medians. Best takes the minimum of the four alternatives on each job before medians. "
           "It needs hindsight.")
    yield ""
    yield from grid("Python|" + SUMMARY, ([tag, *summary(rows, "Direct")] for tag, rows in panels))
    yield "## All alternatives"
    yield ""
    yield ("Bundled calls `speedups.first.map_bundled`. Portable calls `speedups.first.map_once`. "
           "[Direct and Keys](../first-maps/methods.py) use `tuple(map(...))` and a new dictionary, "
           "respectively. Author uses the application's handwritten `fast` function.")
    yield ""
    yield from grid("Python|Control|" + SUMMARY, (
        [tag, control, *summary(rows, control)] for tag, rows in panels for control in CONTROLS))
    yield "## First seed"
    yield ""
    yield ("These are the first twelve distinct batches per application. They also appear in "
           "the totals. Module and operating system caches can carry over across all batches.")
    yield ""
    yield from grid("Python|Control|Jobs|Control ns|Bundled ns|Ratio|W/T/L", first_seed(panels))
    yield "## Largest individual losses"
    yield ""
    yield ("**Here the factor is Bundled divided by the control.** Above one is a slowdown. "
           "The two rows for a control select the largest slowdown and the most extra time, "
           "respectively. They can identify the same job. Short calls are particularly noisy.")
    yield ""
    yield from grid("Python|Control|By|Slot|ID|Size|Shape|Control ns|Bundled ns|Extra ns|Factor", (
        [tag, control, *loss] for tag, rows in panels for control in CONTROLS
        for loss in lost(rows, control)))
    yield "## Traffic"
    yield ""
    yield ("Change starts with a repetitive half and ends with fresh keys. Reverse puts the "
           "same halves in the opposite order. Repeat has eight copies per key at the smallest "
           "size and sixteen at the other sizes. Unique has no duplicate.")
    yield ""
    yield from grid("Shape|Python|Control|" + SUMMARY, groups(panels, (
        (v, lambda c, j, v=v: j["shape"] == v) for v in p.SHAPES)))
    yield "## Length"
    yield ""
    yield from grid("Size|Python|Control|" + SUMMARY, groups(panels, (
        (v, lambda c, j, v=v: j["size"] == v) for v in p.SIZES)))
    yield "## Input type"
    yield ""
    yield from grid("Key type|Python|Control|" + SUMMARY, groups(panels, (
        (v, lambda c, j, v=v: p.KIND[c] == v) for v in p.KINDS)))
    yield "## Length by traffic"
    yield ""
    yield from grid("Size and shape|Python|Control|" + SUMMARY, groups(panels, (
        (f"{size} {shape}", lambda c, j, s=size, h=shape: j["size"] == s and j["shape"] == h)
        for size in p.SIZES for shape in p.SHAPES)))
    yield "## Applications"
    yield ""
    yield ("Each cost is the sum of all 60 calls in nanoseconds. The last two columns compare "
           "Bundled with Direct. See the [guide](README.md) for raw times on each batch.")
    yield ""
    yield from grid("Slot|Python|Type|Direct|Keys|Author|Portable|Best|Bundled|Ratio|W/T/L",
                    applications(panels, kept))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("records", type=Path, nargs=2)
    parser.add_argument("--jobs", choices=p.CODES, help="raw observations for one application")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--out", type=Path)
    output.add_argument("--check", type=Path)
    args = parser.parse_args()
    pin = p.locked()
    records = [p.read(path) for path in args.records]
    raw = ("\n".join(report(records, pin, args.jobs)) + "\n").encode("utf-8")
    if args.out:
        with args.out.open("xb") as target:
            target.write(raw)
    elif args.check:
        need(raw == args.check.read_bytes(), "report differs")
        print("Report verified")
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
