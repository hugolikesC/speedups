"""Recompute the registered two-stage comparisons from two validated records."""
import argparse
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need

TARGETS = ("Portable", "Bundled")
ALL = (*p.METHODS, "Best")
SUMMARY = "Python|Method|Control|Jobs|Control ns|Method ns|Ratio|W/T/L"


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
            values["Best"] = min(values[k] for k in ("Direct", "Keys", "Author"))
            yield code, index, values


def totals(pairs):
    left = sum(a for a, _ in pairs)
    right = sum(b for _, b in pairs)
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    return [len(pairs), left, right, f"{left/right:.5f}", f"{wins}/{ties}/{len(pairs)-wins-ties}"]


def paired(rows, control, target, median=False):
    if not median:
        return totals([(v[control], v[target]) for _, _, v in rows])
    groups = defaultdict(list)
    for code, index, values in rows:
        job = p.JOBS[index]
        groups[code, job["n"], job["shape"]].append((values[control], values[target]))
    medians = []
    for group in groups.values():
        need(len(group) == len(p.SEEDS) == 5, "incomplete seed group")
        medians.append(tuple(sorted(column)[2] for column in zip(*group)))
    return totals(medians)


def comparisons(panels, *, controls=ALL, median=False):
    for tag, rows in panels:
        if not rows:
            continue
        for target in TARGETS:
            for control in controls:
                if target != control:
                    yield [tag, target, control, *paired(rows, control, target, median)]


def lost(rows, control, target):
    slower = [(code, index, times[control], times[target])
              for code, index, times in rows if times[control] < times[target]]
    if not slower:
        yield ["None", *["—"]*8]
        return
    for name, key in (("Factor", lambda v: Fraction(v[3], v[2])),
                      ("Extra ns", lambda v: v[3]-v[2])):
        code, index, a, b = max(slower, key=key)
        job = p.JOBS[index]
        yield [name, code, index, job["n"], job["k"], a, b, b-a, f"{b/a:.5f}"]


def grouped(panels, keys, group, controls=("Direct",)):
    for key in keys:
        part = [(tag, [(c, i, v) for c, i, v in rows if group(c, p.JOBS[i]) == key])
                for tag, rows in panels]
        for line in comparisons(part, controls=controls):
            yield [key, *line]


def applications(panels, kept):
    for code in kept:
        for tag, rows in panels:
            selected = [row for row in rows if row[0] == code]
            sums = [sum(times[m] for _, _, times in selected) for m in ALL]
            effects = [value for target in TARGETS
                       for value in paired(selected, "Direct", target)[-2:]]
            yield [code, tag, p.RAW[code], p.PREPARED[code], *sums, *effects]


def details(panels, code, kept):
    need(code in kept, "select an eligible slot")
    yield "# First calls in " + code
    yield ""
    yield "Each time is one complete call in nanoseconds. Best is the fastest handwritten time."
    yield ""
    yield from grid("ID|Python|Seed|n|k|Direct|Keys|Author|Portable|Bundled|Best", (
        [i, tag, p.JOBS[i]["seed"], p.JOBS[i]["n"], p.JOBS[i]["k"],
         *(times[method] for method in ALL)]
        for tag, rows in panels for c, i, times in rows if c == code))


def report(records, pin, jobs=None):
    kept, failed = p.pair(records, pin)
    panels = [(r["runtime"]["python"], list(observations(r, kept))) for r in records]
    if jobs:
        yield from details(panels, jobs, kept)
        return
    yield "# Two-stage maps on distinct inputs"
    yield ""
    yield (f"{len(kept)} of 99 applications completed all five methods on both builds. "
           f"Each contributes {len(p.JOBS)} first calls per method on each build. Half have "
           "unique intermediate values. The rest repeat each intermediate 16 times. The "
           "[registered plan](PLAN.md) charges the first call after imports, including choices, "
           "preparation and construction of the complete ordered tuple. Startup, loading the "
           "extension and checking the answer are outside the clock.")
    yield ""
    yield "## Failures and exclusions"
    yield ""
    if failed:
        yield (f"{len(failed)} slots were excluded from both builds. Any failure removes the "
               "whole application from all performance summaries. Job numbers start at zero.")
        yield ""
        yield from grid("Slot|Problems", ([k, ", ".join(v)] for k, v in failed.items()))
    else:
        yield "No missing slots, registration failures, drift or incorrect calls were recorded."
        yield ""
    if not kept:
        yield "No complete applications remain."
        yield ""
        return
    yield "## Primary comparison"
    yield ""
    yield ("Each ratio divides the unrounded control sum by the method sum. **Above one "
           "favors the method.** W/T/L counts faster, tied and slower method calls on "
           "matched jobs. Large batches and expensive functions can dominate sums. Short "
           "calls can be dominated by noise. The same observations appear in later breakdowns.")
    yield ""
    yield from grid(SUMMARY, comparisons(panels, controls=("Direct",)))
    yield "## Other controls"
    yield ""
    yield ("Portable is `map_stages`. Bundled is `map_stages_bundled`. Direct executes "
           "`tuple(map(finish, map(prepare, items)))`. [Keys](controls.py) builds a dictionary "
           "of prepared values on each call. Author is the application's `fast` function. "
           "Best uses hindsight to take the minimum of Direct, Keys and Author on each job.")
    yield ""
    yield from grid(SUMMARY, comparisons(panels, controls=ALL[1:]))
    yield "## Distinct and repeated intermediates"
    yield ""
    yield from grid("Shape|" + SUMMARY,
                    grouped(panels, p.SHAPES, lambda c, j: j["shape"], controls=ALL))
    yield "## Sensitivity to the seeds"
    yield ""
    yield ("For each application, size and shape, take the third of five values for each "
           "method independently. Sum and compare those medians. Best takes its minimum before "
           "the medians. A group is one application, size and shape.")
    yield ""
    yield from grid(SUMMARY.replace("Jobs", "Groups"), comparisons(panels, median=True))
    yield f"The following table uses only the first seed, {p.SEEDS[0]}."
    yield ""
    yield from grid(SUMMARY, comparisons([
        (tag, [row for row in rows if p.JOBS[row[1]]["seed"] == p.SEEDS[0]])
        for tag, rows in panels]))
    yield "## Largest individual losses"
    yield ""
    yield ("**Here the factor is method time divided by control time.** Above one means a "
           "slowdown. The greatest factor and greatest extra time may occur on different jobs. "
           "n counts raw items and k counts distinct intermediate values.")
    yield ""
    yield from grid("Python|Method|Control|By|Slot|ID|n|k|Control ns|Method ns|Extra ns|Factor", (
        [tag, target, control, *loss] for tag, rows in panels for target in TARGETS
        for control in ALL if target != control for loss in lost(rows, control, target)))
    for heading, title, keys, subset in (
        ("Length", "n", p.SIZES, lambda c, j: j["n"]),
        ("Length and shape", "n and shape",
         [f"{n} {shape}" for n in p.SIZES for shape in p.SHAPES],
         lambda c, j: f"{j['n']} {j['shape']}"),
        ("Raw type", "Raw", p.KINDS, lambda c, j: p.RAW[c]),
        ("Intermediate type", "Prepared", p.KINDS, lambda c, j: p.PREPARED[c]),
        ("Type pairs", "Raw to prepared",
         [a + " to " + b for a in p.KINDS for b in p.KINDS],
         lambda c, j: p.RAW[c] + " to " + p.PREPARED[c]),
    ):
        yield "## " + heading
        yield ""
        yield from grid(title + "|" + SUMMARY, grouped(panels, keys, subset))
    yield "## All matched applications"
    yield ""
    yield ("Each cost sums all 30 calls in nanoseconds. D/P and D/B compare Direct with "
           "Portable and Bundled, respectively. The associated W/T/L columns compare each "
           "method with Direct. See the [guide](README.md) for individual batch records.")
    yield ""
    yield from grid("Slot|Python|Raw|Prepared|Direct|Keys|Author|Portable|Bundled|Best|D/P|"
                    "P W/T/L|D/B|B W/T/L", applications(panels, kept))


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
