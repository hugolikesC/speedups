"""Compare first-batch times on paired applications, preserving each observation."""
import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p

CONTROLS = ("Direct", "Keys", "Author", "Best")


def grid(labels, rows):
    names = labels.split("|")
    for row in (names, ["---"]*len(names), *rows):
        p.need(len(row) == len(names), "table width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def times(record, kept):
    for code in kept:
        for i, row in enumerate(record["entries"][code]["rows"]):
            values = dict(zip(row["order"], row["ns"]))
            values["Best"] = min(values[k] for k in CONTROLS[:3])
            yield code, i, values


def ratio(n):
    return f"{float(n):.4f}"


def ms(n):
    return f"{n/1_000_000:.5f}"


def tally(pairs):
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    return f"{wins}/{ties}/{len(pairs)-wins-ties}"


def total(pairs):
    return ratio(sum(a for a, _ in pairs) / sum(b for _, b in pairs))


def middle(ns):
    ordered = sorted(ns)
    p.need(len(ns) == 4, "expect four seeds")
    return ordered[1]+ordered[2]


def metrics(rows, control, single=False):
    # The same 12 lengths and traffic patterns recur in each seed set.
    pairs, groups, ratios = [], {}, []
    for code, index, values in rows:
        job = p.JOBS[index]
        a, b = values[control], values["Map"]
        pairs.append((a, b))
        ratios.append((Fraction(a, b), code, index))
        groups.setdefault((code, job["size"], job["shape"]), []).append((a, b))
    gm = exp(fsum(log(a/b) for a, b in pairs) / len(pairs))
    low, slot, job = min(ratios)
    summary = [len(rows), ms(sum(a for a, _ in pairs)), ms(sum(b for _, b in pairs)),
               total(pairs), ratio(gm), tally(pairs), f"{ratio(low)} at {slot}/{job}"]
    if single:
        return summary
    medians = [tuple(middle(t) for t in zip(*group)) for group in groups.values()]
    return [*summary, total(medians), tally(medians)]


COST = "Jobs|Control ms|Map ms|Ratio|GM|W/T/L|Worst"
FULL = COST + "|Median ratio|Median W/T/L"


def grouped(panels, key, values):
    output = []
    for v in values:
        for tag, rows in panels:
            subset = [row for row in rows if key(row[0], p.JOBS[row[1]]) == v]
            if subset:
                for name in CONTROLS:
                    output.append([v, tag, name, *metrics(subset, name)])
    return output


def application_rows(panels, kept):
    for code in kept:
        for tag, rows in panels:
            group = [(p.JOBS[i], t) for c, i, t in rows if c == code]
            direct = [(t["Direct"], t["Map"]) for _, t in group]
            shapes = [total([(t["Direct"], t["Map"]) for j, t in group if j["shape"] == shape])
                      for shape in p.SHAPES]
            yield [code, tag, p.KIND[code], p.BAND[code], tally(direct), *shapes,
                   *(total([(t[k], t["Map"]) for _, t in group]) for k in CONTROLS)]


def details(code, panels, kept):
    p.need(code in kept, "supply an eligible application")
    yield "# Raw times for " + code
    yield ""
    yield "Each method time is one complete first call in nanoseconds. All four see the same input."
    yield ""
    yield from grid("ID|Python|Seed|Length|Shape|Distinct|Direct|Keys|Map|Author", (
        [i, tag, p.JOBS[i]["seed"], p.JOBS[i]["size"], p.JOBS[i]["shape"], p.JOBS[i]["unique"],
         *(t[k] for k in p.METHODS)] for tag, rows in panels for c, i, t in rows if c == code))


def render(records, data, lock, jobs=None):
    kept, failures = p.pair(records, data, lock)
    panels = [(tag, list(times(r, kept))) for tag, r in zip(p.BUILDS, records)]
    if jobs:
        yield from details(jobs, panels, kept)
        return
    versions = " and ".join(r["runtime"]["python"] for r in records)
    yield "# Mapping a first batch without training"
    yield ""
    yield (f"{len(kept)} of 99 applications qualified on CPython {versions}. "
           "Each has 48 synthetic batches. The two builds used the same arm64 Mac. "
           "Each time covers one call through its complete ordered reply, including all choices "
           "and construction of any per-call tables. Imports and caller input creation are separate.")
    yield ""
    if failures:
        yield "## Missing, rejected and failed applications"
        yield ""
        yield from grid("Slot|Reason", ([c, ", ".join(why)] for c, why in failures.items()))
    if not kept:
        yield "No pairs qualified."
        yield ""
        return
    yield "## Primary comparison with Direct"
    yield ""
    yield ("Times in milliseconds sum all calls. Ratio divides the control sum by the Map sum. "
           "Above one favors Map. GM weights each job equally using the geometric mean of its ratios. "
           "W/T/L counts Map wins, ties and losses before rounding. Worst gives the lowest ratio, "
           "application and zero-based job ID.")
    yield ""
    yield ("For the median columns, take the two middle durations of the four fresh seed batches "
           "per application, length and shape, and average them for each method. Divide sums of these "
           "medians and count paired median wins. Best takes the fastest control on each job before "
           "that calculation. It uses hindsight.")
    yield ""
    yield from grid("Python|"+FULL, ([tag, *metrics(rows, "Direct")] for tag, rows in panels))
    yield ("[Map](frozen/first.py) uses the frozen one-call adapter. [Direct and Keys](methods.py) "
           "use a direct loop and a fresh dictionary respectively. Author calls each application's "
           "own fast implementation. Inspect the [plan](PLAN.md) and [replay guide](README.md) "
           "before inferring anything about a new workload.")
    yield ""
    yield "## All batches"
    yield ""
    yield from grid("Python|Control|"+FULL,
                    ([tag, name, *metrics(rows, name)] for tag, rows in panels for name in CONTROLS))
    yield "## First seed alone"
    yield ""
    yield "These are the first 12 different batches per application. They also appear in the totals."
    yield ""
    yield from grid("Python|Control|"+COST, (
        [tag, name, *metrics([r for r in rows if p.JOBS[r[1]]["seed"] == p.SEEDS[0]], name, True)]
        for tag, rows in panels for name in CONTROLS))
    yield "## Traffic"
    yield ""
    yield ("Repeat uses 16 copies of each key. Change starts with a repetitive half and ends with new "
           "keys. Reverse swaps the same two halves. Unique never repeats a key.")
    yield ""
    yield from grid("Shape|Python|Control|"+FULL, grouped(
        panels, lambda c, j: j["shape"], p.SHAPES))
    yield "## Length and traffic"
    yield ""
    yield from grid("Length and shape|Python|Control|"+FULL, grouped(
        panels, lambda c, j: f"{j['size']} {j['shape']}", [f"{n} {s}" for n in p.SIZES for s in p.SHAPES]))
    yield "## Input type and traffic"
    yield ""
    yield from grid("Type and shape|Python|Control|"+FULL, grouped(
        panels, lambda c, j: f"{p.KIND[c]} {j['shape']}", [f"{k} {s}" for k in p.KINDS for s in p.SHAPES]))
    yield "## Assigned cost level"
    yield ""
    yield "The task design prompts are descriptive. An actual conversion can cost more or less."
    yield ""
    yield from grid("Prompt|Python|Control|"+FULL, grouped(
        panels, lambda c, j: p.BAND[c], p.BANDS))
    yield "## Every paired application"
    yield ""
    yield ("The first five comparison columns use Direct. The last four give ratios of summed "
           "times against each comparator over the complete application. Narrow gaps can be noise.")
    yield ""
    yield from grid("Slot|Python|Type|Prompt|W/T/L|Repeat|Unique|Change|Reverse|Direct|Keys|Author|Best",
                    application_rows(panels, kept))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*")
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--jobs", choices=p.CODES, metavar="CODE")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path)
    mode.add_argument("--check", type=Path)
    args = parser.parse_args()
    lock = p.locked(args.entries)
    data = p.admitted(lock)
    paths = args.files or [p.HERE / f"py{tag}.json" for tag in ("313", "315")]
    result = "\n".join(render([p.read(file) for file in paths], data, lock, args.jobs)).encode("utf-8")
    if args.out:
        with args.out.open("xb") as f:
            f.write(result)
    elif args.check:
        p.need(result == args.check.read_bytes(), "report changed")
        print("Verified", args.check.name)
    else:
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
