"""Count conversions in a separate, untimed diagnostic after the first-map study."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
import study as s
from tables import grid


def instrument(compiled, helpers, name, payload, job):
    items, answer = payload
    code = helpers[0] if name == "Map" else helpers[1]
    with s.module(compiled, "task") as app, s.module(code, "method") as lib:
        run = lib.map_once if name == "Map" else getattr(lib, name.lower())
        calls = 0

        def counted(x):
            nonlocal calls
            calls += 1
            return app.convert(x)

        batch = s.fresh(items)
        result = run(counted, batch)
        p.need(batch == items and s.equal(result, answer) and s.stamp(result) == job["answer"],
               "diagnostic result changed")
        return calls


def count_app(code, lock, entries, data, helpers):
    current, compiled, payloads = s.prepare(lock, entries, code)
    p.need(p.wire(current) == p.wire(data["entries"][code]), "registration changed for " + code)
    counts = []
    for payload, job in zip(payloads, current["jobs"], strict=True):
        counts.append([instrument(compiled, helpers, name, payload, job) for name in p.METHODS[:3]])
    return counts


def expected(code):
    """Derive counts independently from the shuffled positions, without importing entries."""
    counts = []
    for seed in p.SEEDS:
        for size in p.SIZES:
            for indices in s.layouts(code, seed, size):
                keys = len(set(indices))
                prefix = indices[:min(512, 32+size//16)]
                if size < 32 or 4*len(set(prefix)) > 3*len(prefix):
                    predicted = size
                else:
                    # In this experiment all reusable batches fit across the two blocks.
                    # The bound also counts any repeated keys that appear in both blocks.
                    p.need(size <= 8192 and len(set(indices[:4096]))+len(set(indices[4096:])) <= 4096,
                           "review block eviction before applying this diagnostic to a new input")
                    predicted = keys
                counts.append([size, keys, predicted])
    return counts


def receipt(records, kept, counts):
    return dict(format="first-map-calls-1", diagnostic=p.digest(Path(__file__).read_bytes()),
                recordings=list(map(p.mark, records)), methods=list(p.METHODS[:3]),
                counts={code: counts(code) for code in kept})


def verified(value, records, kept):
    p.need(p.wire(value) == p.wire(receipt(records, kept, expected)), "incorrect count evidence")


def joined(kept, records, receipt):
    for code in kept:
        for i, counts in enumerate(receipt["counts"][code]):
            times = []
            for record in records:
                row = record["entries"][code]["rows"][i]
                times.append(dict(zip(row["order"], row["ns"])))
            yield code, i, counts, times


def metrics(rows):
    direct, keys, mapped = (sum(col) for col in zip(*(row[2] for row in rows)))
    fewer = [r for r in rows if r[2][2] < r[2][0]]
    both = sum(all(t["Map"] < t["Direct"] for t in r[3]) for r in fewer)
    losses = sum(all(t["Map"] > t["Direct"] for t in r[3]) for r in fewer)
    ratios = [sum(r[3][i]["Direct"] for r in rows) / sum(r[3][i]["Map"] for r in rows)
              for i in (0, 1)]
    return [len(rows), direct, keys, mapped, f"{100*(direct-mapped)/direct:.2f}%", len(fewer),
            both, losses, *(f"{x:.4f}" for x in ratios)]


METRICS = ("Jobs|Direct calls|Keys calls|Map calls|Avoided|Fewer|Faster twice|Slower twice|"
           "3.13 ratio|3.15 ratio")


def render(rows, jobs=None):
    if jobs:
        subset = [r for r in rows if r[0] == jobs]
        p.need(subset, "supply a qualifying code")
        yield "# Conversion calls and paired times for " + jobs
        yield ""
        yield from grid("Job|Size|Shape|Direct calls|Keys calls|Map calls|"
                        "Direct ns 3.13|Map ns 3.13|Direct ns 3.15|Map ns 3.15", (
            [i, p.JOBS[i]["size"], p.JOBS[i]["shape"], *counts,
             *(t[name] for t in times for name in ("Direct", "Map"))]
            for _, i, counts, times in subset))
        return
    yield "# When did fewer conversions save elapsed time?"
    yield ""
    yield ("This follow-up counts calls after the [first-batch comparison](RESULTS.md). "
           "Its wrappers take no new timings. Each method must still return the same complete "
           "answers. The ratios come directly from the original uninstrumented recordings. "
           "The handwritten method is omitted because it can bypass the conversion function.")
    yield ""
    if not rows:
        yield "No application qualified on both versions."
        yield ""
        return
    yield ("Avoided is the share of Direct calls that Map skipped. Fewer counts jobs with a strict "
           "reduction. Faster twice and Slower twice count those reduced jobs where Map took less "
           "or more time respectively than Direct on both builds. Remaining cases split or tied. "
           "Ratios divide summed Direct time by summed Map time over all jobs in the row.")
    yield ""
    yield from grid("Group|"+METRICS, [["All", *metrics(rows)]])
    yield "## Length and traffic"
    yield ""
    entries = []
    for n in p.SIZES:
        for shape in p.SHAPES:
            selected = [r for r in rows if p.JOBS[r[1]]["size"] == n and p.JOBS[r[1]]["shape"] == shape]
            entries.append([n, shape, *metrics(selected)])
    yield from grid("Length|Shape|"+METRICS, entries)
    yield "## Conversion counts relative to the controls"
    yield ""
    groups = []
    for label, test in (
            ("Same calls as Direct", lambda d, k, m: m == d),
            ("Fewer calls than Direct", lambda d, k, m: m < d),
            ("More calls than Keys", lambda d, k, m: m > k)):
        group = [r for r in rows if test(*r[2])]
        if group:
            groups.append([label, *metrics(group)])
    yield "The last group can overlap the preceding two."
    yield ""
    yield from grid("Comparison|" + METRICS, groups)
    yield "## Reproduction"
    yield ""
    yield ("From this directory run `python3 -I -B -S calls.py --check CALLS.md` to check the "
           "original pair, count record and report. The checker reconstructs input equality from "
           "the generator's index sequences. Use `python3 -I -B -S calls.py --replay` to rerun the "
           "trusted applications with counted callbacks, or `--jobs CODE` to show one slot's data.")
    yield ""
    yield ("For a new recording, first complete both measurements and the [ordinary checks](README.md). "
           "In a copy with unused output paths run `python3 -I -B -S calls.py --record` to write "
           "`calls.json`, then `python3 -I -B -S calls.py --out CALLS.md`. The diagnostic has its "
           "own source digest and does not change the registered experiment.")
    yield ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    one = parser.add_mutually_exclusive_group()
    one.add_argument("--record", action="store_true")
    one.add_argument("--replay", action="store_true")
    one.add_argument("--check", type=Path)
    one.add_argument("--out", type=Path)
    parser.add_argument("--jobs", choices=p.CODES, metavar="CODE")
    parser.add_argument("--entries", type=Path, default=p.HERE/"entries")
    args = parser.parse_args()
    if args.jobs and (args.record or args.replay):
        parser.error("--jobs belongs to a report")
    entries = args.entries.resolve()
    lock = p.locked(entries)
    data = p.admitted(lock)
    records = [p.read(p.HERE / f"py{tag}.json") for tag in ("313", "315")]
    kept, _ = p.pair(records, data, lock)
    file = p.HERE / "calls.json"
    if args.record:
        p.need(not file.exists(), "use an unused calls.json path")
    else:
        saved = p.read(file)
        verified(saved, records, kept)
    if args.record or args.replay:
        helpers = s.helpers(lock)
        counted = receipt(records, kept, lambda code: count_app(code, lock, entries, data, helpers))
        p.need(lock == p.locked(entries), "source drift during counting")
        if args.record:
            verified(counted, records, kept)
            p.save(file, counted)
        else:
            p.need(p.wire(saved) == p.wire(counted), "count replay mismatch")
            print("Replayed", len(kept), "applications")
        return
    rows = list(joined(kept, records, saved))
    raw = "\n".join(render(rows, args.jobs)).encode("utf-8")
    if args.check:
        p.need(raw == args.check.read_bytes(), "changed diagnostic report")
        print("Verified", args.check.name)
    elif args.out:
        with args.out.open("xb") as f:
            f.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
