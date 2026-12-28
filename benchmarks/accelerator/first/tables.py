"""Produce the paired contest report or inspect every measured job of one method."""
import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p

COMPARISONS = ("Direct", "Generic", "Special", "Best")


def grid(labels, lines):
    head = labels.split("|")
    for row in (head, ["---"]*len(head), *lines):
        p.need(len(row) == len(head), "wrong column count")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def us(ns):
    return f"{ns/1000:.3f}"


def ratio(v):
    return f"{float(v):.4f}"


def metrics(rows, build, method, control):
    pairs = [(i, t[build][control], t[build][method]) for i, _, t in rows]
    if not pairs:
        return [0] + ["—"]*6
    wins = sum(a > b for _, a, b in pairs)
    ties = sum(a == b for _, a, b in pairs)
    c = sum(a for _, a, _ in pairs)
    m = sum(b for _, _, b in pairs)
    low, index = min((Fraction(a, b), i) for i, a, b in pairs)
    gm = exp(fsum(log(a/b) for _, a, b in pairs) / len(pairs))
    return [len(pairs), us(c), us(m), ratio(c/m), ratio(gm),
            f"{wins}/{ties}/{len(pairs)-wins-ties}", f"{ratio(low)} at {index}"]


METRICS = "Jobs|Control µs|Entry µs|Ratio|GM|W/T/L|Lowest ratio at job"


def cells(rows, family=None):
    for load, scope in p.CELLS:
        yield load, scope, [r for r in rows if (r[1]["traffic"], r[1]["scope"]) == (load, scope)
                            and (family is None or p.FAMILY[r[1]["app"]] == family)]


def job_details(method, rows, eligible):
    p.need(method in eligible, "supply a qualifying code for this stage")
    yield "# Individual first calls for " + method
    yield ""
    yield "Each time is one observed call in nanoseconds. The row ID indexes the stage's job list."
    yield ""
    yield from grid("Job|App|Seed|Traffic|Scope|Python|Direct|Frame|Across|Special|" + method, (
        [i, job["app"], job["seed"], job["traffic"], job["scope"], tag,
         *(pair[b][name] for name in (*p.CONTROLS, method))]
        for i, job, pair in rows for b, tag in enumerate(p.BUILDS)))


def exclusions(records, lock, panel, rows, problems):
    repeats = [i for i, j in enumerate(panel["jobs"]) if j["repeat"] is not None]
    lost = len(panel["jobs"]) - len(repeats) - len(rows)
    yield "## Pairing and failures"
    yield ""
    yield (f"{len(panel['jobs'])} scheduled jobs, {len(repeats)} exact repeats, "
           f"{lost} jobs dropped for control failures and {len(rows)} compared on both builds.")
    yield ""
    if repeats:
        yield "Duplicate job IDs " + ", ".join(map(str, repeats)) + "."
        yield ""
    if problems:
        yield ("A failed probe or job excludes an entry for the entire stage on both builds. "
               "A failed control excludes that job for every entry on both builds.")
        yield ""
        yield from grid("Build|Method|Stage or job ID|Reason", (
            [build, code, job, lock["rejected"].get(code, status)]
            for build, code, job, status in problems))
    else:
        yield "No missing, rejected or failed entries and no failed control calls in this stage."
        yield ""


def detail(rows, group, by_family=False):
    headings = "Slot|Python|" + ("Family|" if by_family else "") + "Traffic|Scope|Control|" + METRICS
    output = []
    for code in group:
        for b, tag in enumerate(p.BUILDS):
            for family in p.FAMILIES if by_family else (None,):
                prefix = [code, tag] + ([family] if family else [])
                for load, scope, subset in cells(rows, family):
                    for control in COMPARISONS:
                        output.append([*prefix, load, scope, control, *metrics(subset, b, code, control)])
    yield from grid(headings, output)


def render(records, lock, choice, panel, jobs=None):
    rows, eligible, problems = p.pair(records, lock, choice, panel)
    if jobs is not None:
        yield from job_details(jobs, rows, eligible)
        return
    dev = choice is None
    labels = p.slots(choice)
    if dev:
        choice = p.choose(records, lock, panel)
    group = [c for c in choice["picks"] if c in eligible]
    first = choice["picks"][0]
    versions = " and ".join(r["runtime"]["python"] for r in records)
    yield "# " + ("Development screen" if dev else "Confirmation on 75 other applications")
    yield ""
    yield (f"One complete call per method and distinct input on CPython {versions}, on one arm64 "
           "Mac. The clock includes all job setup and returned results. It excludes interpreter "
           "startup, imports, caller input generation and answer checking. There is no training.")
    yield ""
    yield (f"{len(eligible)} of {len(labels)} entries qualified on both builds. "
           "The fixed development choices in order were " + ", ".join(choice["picks"]) + ".")
    yield ""
    yield ("Times are sums in microseconds. Ratio divides the control sum by the entry sum. "
           "GM gives the geometric mean of the individual ratios. Above one favors the entry. "
           "W/T/L counts strict entry wins, ties and losses before rounding. IDs are zero-based "
           "in the stage's job list. A first frame and a whole job use different inputs.")
    yield ""
    yield ("Generic takes the fastest of Direct, Frame and Across on each job. Best also includes "
           "the handwritten Special. Both use hindsight. The [plan](PLAN.md) fixes all comparisons. "
           "See [reproduction](README.md) for every outcome and source check.")
    yield ""
    if not dev:
        yield f"## Primary comparison of {first} with Direct on one frame"
        yield ""
        if first not in eligible:
            yield "The first pick failed. No substitute was used."
            yield ""
        else:
            yield from grid("Slot|Python|Traffic|" + METRICS, (
                [first, tag, load, *metrics(part, b, first, "Direct")]
                for b, tag in enumerate(p.BUILDS) for load, scope, part in cells(rows) if scope == "first"))
        yield ("The recorded single calls can vary with system load and interpreter behavior. "
               "The three seed sets are repeated trials on the same application families.")
        yield ""
    if dev:
        yield "## Development order against Generic"
        yield ""
        yield ("The ordering uses the lower of the two unrounded build-specific geometric means. "
               "Family picks were " + ", ".join(f"{family} {choice['families'][family][0]}"
                                                for family in p.FAMILIES) + ".")
        yield ""
        yield from grid("Rank|Slot|Python|" + METRICS, (
            [rank, code, tag, *metrics(rows, b, code, "Generic")]
            for rank, code in enumerate(choice["overall"], 1) for b, tag in enumerate(p.BUILDS)))
    yield from exclusions(records, lock, panel, rows, problems)
    if group:
        yield "## Qualifying finalists across all scheduled mixes"
        yield ""
        yield "Whole jobs can dominate summed times. Inspect single-frame results separately."
        yield ""
        yield from grid("Slot|Python|Control|" + METRICS, (
            [code, tag, control, *metrics(rows, b, code, control)]
            for code in group for b, tag in enumerate(p.BUILDS)
            for control in (*p.CONTROLS, "Generic", "Best")))
        yield "## By request length and traffic"
        yield ""
        yield from detail(rows, group)
        if not dev:
            yield "## By family, request length and traffic"
            yield ""
            yield from detail(rows, group, by_family=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--jobs", choices=p.CODES, metavar="CODE")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    lock = p.locked(args.entries)
    choice = None if args.development else p.selected(lock)
    stage = "dev" if args.development else "confirm"
    records = [p.read(p.HERE / f"{stage}{tag}.json") for tag in ("313", "315")]
    panel = p.panel_for(lock, choice)
    result = "\n".join(render(records, lock, choice, panel, args.jobs)).encode("utf-8")
    if args.check:
        p.need(args.check.read_bytes() == result, "report changed")
        print("Verified", args.check.name)
    else:
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
