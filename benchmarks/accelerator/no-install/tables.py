"""Render verified fresh-process results without importing or installing Speedups."""
import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema as p


def ms(ns):
    return f"{ns / 1_000_000:.5f}"


def table(head, rows):
    yield "| " + " | ".join(head) + " |"
    yield "| " + " | ".join(["---"]*len(head)) + " |"
    for row in rows:
        p.need(len(row) == len(head), "column count")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def groups(pin, records):
    for py in p.BUILDS:
        rec = records[py]
        for n, shape in p.CASES:
            blocks = [{r["method"]: r for r in runs}
                      for job, runs in zip(pin["jobs"], rec["blocks"], strict=True)
                      if (job["n"], job["shape"]) == (n, shape)]
            p.need(len(blocks) == 5, "incomplete case")
            yield [rec["python"], n, shape], blocks


def contrast(blocks, method, reference):
    a = [block[reference]["launch"] for block in blocks]
    b = [block[method]["launch"] for block in blocks]
    gaps = [y-x for x, y in zip(a, b, strict=True)]
    wins = sum(d < 0 for d in gaps)
    ties = gaps.count(0)
    return [f"{median(a)/median(b):.5f}", f"{wins}/{ties}/{len(gaps)-wins-ties}",
            ms(max(0, max(gaps)))]


def results(pin, records):
    for label, blocks in groups(pin, records):
        for method in p.METHODS[2:]:
            values = [ms(median(b[m]["launch"] for b in blocks)) for m in ("Direct", "Keys", method)]
            yield [*label, method, *values, *contrast(blocks, method, "Direct"),
                   *contrast(blocks, method, "Keys")]


def components(pin, records):
    for label, blocks in groups(pin, records):
        for method in p.METHODS:
            yield [*label, method,
                   *(ms(median(b[method][k] for b in blocks)) for k in p.CLOCKS)]


def report(pin, records):
    p.need(set(records) == set(p.BUILDS), "both builds required")
    yield "# Time to the first complete answer with local files"
    yield ""
    yield ("Each build ran 20 catalogue jobs with five fresh processes per job. "
           "Every input row differs. Shared repeats product labels after the unique record "
           "suffix is removed. Unique keeps every label distinct. The [study plan](PLAN.md) "
           "specifies the seeds, balanced orders and exact clock boundaries.")
    yield ""
    yield ("All methods start with local files. File uses trusted Python source. Zip and "
           "Native verify a wheel in the new interpreter. Native also extracts three files "
           "and cleans up before signaling completion. All launches include interpreter "
           "startup, source parsing, input preparation, imports and the full calculation. "
           "File acquisition and installation are outside the experiment.")
    yield ""
    yield (f"Package revision `{pin['revision']}`. Registration digest `{p.stamp(pin)}`. "
           "Operating-system caches may be warm. Each child starts with fresh module state.")
    yield ""
    for py in p.BUILDS:
        rec = records[py]
        yield f"- CPython {rec['python']} on macOS {rec['macos']} arm64."
    yield ""
    yield "## Launch to answer against both controls"
    yield ""
    yield ("Direct applies both functions to every row. Keys computes the expensive second "
           "function once per distinct label and restores order. Times are medians in ms "
           "over five seeds. Each ratio divides the control median by the method median "
           "before rounding. Above one favors the method. W/T/L counts the method’s wins, "
           "ties and losses on paired jobs. Loss is its largest positive delay in ms "
           "against that control, or zero if it never lost.")
    yield ""
    head = ["Python", "Rows", "Labels", "Method"]
    yield from table(head + ["Direct", "Keys", "Method ms", "Direct ratio", "W/T/L", "Loss",
                             "Keys ratio", "W/T/L", "Loss"], results(pin, records))
    yield "## Where launch time goes"
    yield ""
    yield ("Setup covers the selected script import and launcher work up to the call. "
           "Lazy imports inside the method count toward compute. Read includes the common "
           "Unicode import. Cleanup covers the native return and temporary file removal. "
           "Inner spans setup through cleanup. Startup ends at the first worker signal "
           "observed by the parent and can overlap reading. Each column is a separate "
           "median in ms. Adding these columns would misstate launch time.")
    yield ""
    yield from table(head + [k.title() for k in p.CLOCKS], components(pin, records))


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("records", type=Path, nargs=2)
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--check", type=Path)
    action.add_argument("--out", type=Path)
    args = cli.parse_args()
    pin = p.locked(regenerate=True)
    raw = ("\n".join(report(pin, p.verify(pin, args.records))) + "\n").encode("utf8")
    if args.check:
        p.need(raw == args.check.read_bytes(), "report changed")
        print("Verified report")
    elif args.out:
        with args.out.open("xb") as stream:
            stream.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
