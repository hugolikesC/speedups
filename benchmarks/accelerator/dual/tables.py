"""Show unfiltered slot status, paired times, losses and individual dual calls."""
import argparse
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p

METRICS = "Jobs|Control ns|Entry ns|Ratio|W/T/L|Lowest ratio @ job|Largest loss ns @ job"


def grid(labels, lines):
    header = labels.split("|")
    yield "| " + " | ".join(header) + " |"
    yield "| " + " | ".join(["---"] * len(header)) + " |"
    for line in lines:
        p.need(len(line) == len(header), "column count")
        yield "| " + " | ".join(map(str, line)) + " |"
    yield ""


def metrics(rows, b, code, control):
    pairs = [(i, t[b][control], t[b][code]) for i, _, t in rows]
    if not pairs or not all(p.success(a) and p.success(c) for _, a, c in pairs):
        return [len(pairs), "incomplete"] + ["—"] * 5
    wins = sum(a > c for _, a, c in pairs)
    ties = sum(a == c for _, a, c in pairs)
    ctrl = sum(a for _, a, _ in pairs)
    entry = sum(c for _, _, c in pairs)
    low, index = min((Fraction(a, c), i) for i, a, c in pairs)
    loss, job = max((c-a, -i) for i, a, c in pairs)
    return [len(pairs), ctrl, entry, f"{ctrl/entry:.5f}", f"{wins}/{ties}/{len(pairs)-wins-ties}",
            f"{float(low):.5f} @ {index}", f"{loss} @ {-job}" if loss > 0 else "none"]


def cases(rows):
    yield "All", rows
    for shape in p.SHAPES:
        yield shape, [row for row in rows if row[1]["shape"] == shape]


def describe(code, status, lock):
    if status == "excluded":
        return "reviewed out, " + lock["rejected"][code]
    if type(status) is dict:
        return ", ".join(c + " " + status[c] for c in p.CASES if c in status)
    return status


def issues(probes, lock, failures):
    rejected = [c for c in p.CODES if any(r["slots"][c] != "ok" for r in probes)]
    yield "## Probe and review exclusions"
    yield ""
    if rejected:
        yield from grid("Slot|3.13|3.15", (
            [code, *(describe(code, record["slots"][code], lock) for record in probes)]
            for code in rejected))
    else:
        yield "All 99 passed both probe runs."
        yield ""
    yield "## Recorded call failures in this stage"
    yield ""
    if failures:
        grouped = {}
        for job, tag, name, reason in failures:
            grouped.setdefault((tag, name, reason), []).append(job)
        yield from grid("Python|Method|Reason|Jobs", (
            [*key, ", ".join(map(str, jobs))] for key, jobs in grouped.items()))
    else:
        yield "Every scheduled call returned the complete expected result."
        yield ""


def job_table(code, rows):
    p.need(code in rows[0][2][0], "method was not scheduled")
    yield "# Individual calls for " + code
    yield ""
    yield "Times are integer nanoseconds. Failed calls carry a status alongside the time if available."
    yield ""
    yield from grid("Job|App|Seed|Length|Shape|Python|Direct|Keys|Map|Author|" + code, (
        [i, job["app"], job["seed"], job["size"], job["shape"], tag,
         *(times[b][c] for c in (*p.CONTROLS, code))]
        for i, job, times in rows for b, tag in enumerate(p.BUILDS)))


def render(data, lock, probes, choice, panel, jobs=None):
    rows, eligible, failures = p.pair(data, lock, probes, choice, panel)
    if jobs:
        yield from job_table(jobs, rows)
        return
    dev = choice is None
    scheduled = p.qualified(probes, lock) if dev else choice["picks"]
    if dev:
        choice = p.choose(data, lock, probes, panel)
    picks = choice["picks"]
    finalists = [code for code in picks if code in eligible]
    versions = " and ".join(rec["runtime"]["python"] for rec in data)
    yield "# " + ("Development on 27 applications" if dev else "Confirmation on 72 other applications")
    yield ""
    yield (f"CPython {versions} on one arm64 Mac. Each method gets one complete call per input. "
           "All lookup and result construction count. Startup, loading code, preparing caller data "
           "and checking answers fall outside the clock.")
    yield ""
    yield (f"{len(eligible)} of {len(scheduled)} scheduled entries qualified on both builds across "
           f"{len(rows)} batches per build. Development choices in order were "
           + (", ".join(picks) if picks else "none") + ".")
    yield ""
    yield ("Ratio divides the sum of control times by the sum of entry times. Above one favors the "
           "entry. W/T/L counts its wins, ties and losses using raw times. Job IDs start at zero. "
           "A control failure marks its affected total incomplete. A failed entry leaves both builds "
           "of this stage. See the [plan](PLAN.md) and [reproduction guide](README.md).")
    yield ""
    yield ("Long batches and costly applications can dominate totals. Applications come from the "
           "previous comparison. Timings on this pool do not establish a general gain on new tasks.")
    yield ""
    if dev:
        yield "## Ranking by total time on both builds"
        yield ""
        yield "The summed integer time decides rank. Exact ties follow spreadsheet order."
        yield ""
        yield from grid("Rank|Slot|Combined ns|Python|Reference|" + METRICS, (
            [rank, code, choice["totals"][code], tag, "Map", *metrics(rows, b, code, "Map")]
            for rank, code in enumerate(choice["ranking"], 1) for b, tag in enumerate(p.BUILDS)))
    else:
        first = picks[0]
        yield f"## Primary comparison of {first} with Map"
        yield ""
        if first not in eligible:
            yield f"{first} failed confirmation. The primary comparison is unavailable. No replacement was made."
            yield ""
        else:
            yield from grid("Slot|Python|Shape|" + METRICS, (
                [first, tag, shape, *metrics(subset, b, first, "Map")]
                for b, tag in enumerate(p.BUILDS) for shape, subset in cases(rows)))
    yield from issues(probes, lock, failures)
    if not finalists:
        return
    yield "## Finalists and all four controls"
    yield ""
    yield ("Direct and Keys assume eligible input types. Map uses the portable two-stage API from 0.21.0. "
           "Author uses the application's own optimized function.")
    yield ""
    yield from grid("Slot|Python|Shape|Control|" + METRICS, (
        [code, tag, shape, ctrl, *metrics(subset, b, code, ctrl)]
        for code in finalists for b, tag in enumerate(p.BUILDS)
        for shape, subset in cases(rows) for ctrl in p.CONTROLS))
    yield "## Against Map by length and traffic"
    yield ""
    yield from grid("Slot|Python|Length|Shape|" + METRICS, (
        [code, tag, n, shape, *metrics(part, b, code, "Map")]
        for code in finalists for b, tag in enumerate(p.BUILDS) for n in p.SIZES
        for shape, part in cases([r for r in rows if r[1]["size"] == n])))
    yield "## Against Map by raw input type"
    yield ""
    yield from grid("Slot|Python|Type|" + METRICS, (
        [code, tag, kind, *metrics([r for r in rows if p.KIND[r[1]["app"]] == kind],
                                  b, code, "Map")]
        for code in finalists for b, tag in enumerate(p.BUILDS) for kind in p.KINDS))


    yield "## Against Map by intermediate type"
    yield ""
    yield from grid("Slot|Python|Type|" + METRICS, (
        [code, tag, kind, *metrics([r for r in rows if p.PREPARED[r[1]["app"]] == kind],
                                  b, code, "Map")]
        for code in finalists for b, tag in enumerate(p.BUILDS) for kind in p.KINDS))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--jobs", choices=p.CODES, metavar="CODE")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path)
    mode.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    lock = p.locked(args.entries)
    probes = p.records("probes")
    frozen = p.selected(lock, probes)
    choice = None if args.development else frozen
    data = p.records(p.stage(choice))
    panel = p.registered(lock, probes, choice)
    result = "\n".join(render(data, lock, probes, choice, panel, args.jobs)).encode("utf-8")
    if args.check:
        p.need(args.check.read_bytes() == result, "report changed")
        print("Verified", args.check.name)
    elif args.out:
        with args.out.open("xb") as handle:
            handle.write(result)
    else:
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
