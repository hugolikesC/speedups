"""Regenerate results from registered evidence without running submitted code."""
import argparse
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p

BASES = ("Cache", "Keys", "Direct", "Map", "Floor")
METRICS = "Jobs|Control ns|Entry ns|Ratio|W/T/L|Lowest ratio @ job|Largest loss ns @ job"


def grid(fields, records):
    n = len(fields.split("|"))
    yield "| " + fields.replace("|", " | ") + " |"
    yield "|" + " --- |"*n
    for row in records:
        p.need(len(row) == n, "column mismatch")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def baseline(times, control):
    if control != "Floor":
        return times[control]
    all_ns = [times[c] for c in p.CONTROLS]
    return min(all_ns) if all(map(p.success, all_ns)) else None


def strongest(rows, build):
    totals = {}
    for control in p.CONTROLS:
        values = [pair[build][control] for _, _, pair in rows]
        if not all(map(p.success, values)):
            return None
        totals[control] = sum(values)
    return min(totals, key=totals.get)


def metrics(rows, build, entry, control):
    triples = [(i, baseline(pair[build], control), pair[build][entry]) for i, _, pair in rows]
    if not triples or any(not p.success(a) or not p.success(b) for _, a, b in triples):
        return [len(rows), "incomplete"] + ["—"] * 5
    wins = sum(a > b for i, a, b in triples)
    ties = sum(a == b for i, a, b in triples)
    left = sum(a for i, a, b in triples)
    right = sum(b for i, a, b in triples)
    ratio, index = min((Fraction(a, b), i) for i, a, b in triples)
    extra, neg = max((b-a, -i) for i, a, b in triples)
    return [len(rows), left, right, f"{left/right:.5f}", f"{wins}/{ties}/{len(rows)-wins-ties}",
            f"{float(ratio):.5f} @ {index}", f"{extra} @ {-neg}" if extra > 0 else "none"]


def explain(status):
    if type(status) is dict:
        return ", ".join(name+" "+status[name] for name in p.CASES if name in status)
    return status


def failures(lock, checks, failed):
    yield "## Exclusions and failures"
    yield ""
    valid = p.eligible(lock, checks)
    excluded = [c for c in p.CODES if c not in valid]
    if excluded:
        yield from grid("Entry|Reviewer|3.13|3.15", (
            [code, p.CODES[(p.CODES.index(code)+37) % 99],
             *(explain(check["slots"][code]) for check in checks)] for code in excluded))
        yield "The source registry records accepted reviews, rejection concerns and operator decisions."
        yield ""
    else:
        yield "All 99 entries passed review and probes on both builds."
        yield ""
    if failed:
        groups = {}
        for i, tag, name, reason in failed:
            groups.setdefault((tag, name, reason), []).append(i)
        yield from grid("Python|Method|Issue|Count|First job", (
            [*key, len(jobs), jobs[0]] for key, jobs in groups.items()))
        yield "Each failed entry is disqualified on both builds. Raw attempts remain in the recordings."
    else:
        yield "Every scheduled call returned the expected answer."
    yield ""


def breakdown(rows):
    for shape in p.SHAPES:
        yield shape, [r for r in rows if r[1]["shape"] == shape]
    for n in p.SIZES:
        yield f"Length {n}", [r for r in rows if r[1]["n"] == n]
    for label, mapping in (("Raw", p.RAW), ("Prepared", p.PREPARED)):
        for kind in p.KINDS:
            yield label+" "+kind, [r for r in rows if mapping[r[1]["app"]] == kind]


def individual(rows, code):
    p.need(code in rows[0][2][0], "entry did not run in this phase")
    yield "# Individual jobs for " + code
    yield ""
    yield "Integer nanoseconds per attempt. A failure carries its status and any recorded duration."
    yield ""
    yield from grid(f"Job|App|Seed|Length|Shape|Python|Direct|Keys|Cache|Map|{code}", (
        [i, job["app"], job["seed"], job["n"], job["shape"], tag,
         *(times[name] for name in (*p.CONTROLS, code))]
        for i, job, pair in rows for tag, times in zip(p.BUILDS, pair)))


def report(lock, checks, choice, data, panel, development, code=None):
    stage_choice = None if development else choice
    rows, complete, failed = p.pair(data, lock, checks, stage_choice, panel)
    if code:
        yield from individual(rows, code)
        return
    picks = choice["picks"]
    versions = [x["runtime"]["python"] for x in data]
    yield "# " + ("Development screen" if development else "Confirmation results")
    yield ""
    yield (f"{len(rows):,} paired jobs per interpreter on CPython {' and '.join(versions)}. "
           "One first call per method and job after loading. See [the plan](PLAN.md).")
    yield ""
    yield ("Ratios divide summed control time by summed entry time. Above one favors the entry. "
           "W/T/L counts strict wins, ties and losses. Job numbers start at zero in the phase registry.")
    yield ""
    yield "Frozen picks in development order are **" + (", ".join(picks) or "none") + "**."
    yield ""
    if development:
        yield "## Development ranking"
        yield ""
        yield "Rank uses combined nanoseconds across both builds. Development comparisons include selection bias."
        yield ""
        yield from grid("Rank|Entry|Combined ns|3.13 Cache|3.13 Keys|3.15 Cache|3.15 Keys", (
            [i, name, choice["totals"][name],
             *(metrics(rows, b, name, ctrl)[3] for b in range(2) for ctrl in ("Cache", "Keys"))]
            for i, name in enumerate(choice["ranking"], 1)))
    elif picks[0] in complete:
        yield f"## Primary outcome for {picks[0]} and the dictionary comparison"
        yield ""
        yield from grid("Python|Control|"+METRICS, (
            [v, ctrl, *metrics(rows, b, picks[0], ctrl)] for b, v in enumerate(versions)
            for ctrl in ("Cache", "Keys")))
    else:
        yield f"**Primary outcome unavailable.** {picks[0]} failed confirmation. No substitute was chosen."
        yield ""
    yield "## Full comparisons"
    yield ""
    yield ("Best is the fastest single control in aggregate on that build. Floor uses the lowest "
           "control time for each job. Both use hindsight. A failed control leaves the affected "
           "comparison incomplete. Sorted by development rank.")
    yield ""
    ranked = [c for c in choice["ranking"] if c in complete]
    for b, v in enumerate(versions):
        best = strongest(rows, b)
        yield f"### CPython {v}"
        yield ""
        yield "Best single control was " + (best or "unavailable") + "."
        yield ""
        yield from grid("Entry|Control|"+METRICS, (
            [c, ctrl + (" (best)" if ctrl == best else ""), *metrics(rows, b, c, ctrl)]
            for c in ranked for ctrl in BASES))
        if not development:
            yield "#### By reuse shape"
            yield ""
            yield from grid("Entry|Shape|Control|"+METRICS, (
                [c, label, ctrl, *metrics(subset, b, c, ctrl)] for label, subset in breakdown(rows)
                if label in p.SHAPES for c in ranked for ctrl in BASES))
            if picks[0] in complete:
                yield "#### Primary entry by length and type"
                yield ""
                yield from grid("Subset|Control|"+METRICS, (
                    [label, ctrl, *metrics(subset, b, picks[0], ctrl)] for label, subset in breakdown(rows)
                    if label not in p.SHAPES for ctrl in ("Cache", "Keys")))
    yield from failures(lock, checks, failed)
    yield ("Expensive jobs can dominate these sums. Shared standard library state, scheduling noise "
           "and the choice of applications limit generalization. There is no guaranteed speedup.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--stages", type=Path, default=p.POOL)
    parser.add_argument("--jobs", choices=p.CODES)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--out", type=Path)
    output.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    p.POOL = args.stages
    lock = p.locked(args.entries)
    checks = p.records("probes")
    choice = p.selected(lock, checks)
    stage = "dev" if args.development else "confirm"
    panel = p.registered(lock, checks, None if args.development else choice)
    lines = report(lock, checks, choice, p.records(stage), panel, args.development, args.jobs)
    raw = ("\n".join(lines) + "\n").encode("utf-8")
    p.need(len(raw) < p.LIMIT, "oversized report")
    if args.check:
        p.need(raw == args.check.read_bytes(), "table drift")
        print("Verified", args.check.name)
    elif args.out:
        with args.out.open("xb") as stream:
            stream.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
