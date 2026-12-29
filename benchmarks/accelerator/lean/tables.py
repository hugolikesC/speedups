"""Paired comparisons and diagnostic breakdown from checked seven-way launches."""
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as p

render = p.component("tables.py")
table, ms = render.table, render.ms
HEADER = ["Python", "Rows", "Labels", "Method"]


def groups(pin, records):
    for py in p.BUILDS:
        rec = records[py]
        for n, shape in p.CASES:
            blocks = [{r["method"]: r for r in block}
                      for job, block in zip(pin["jobs"], rec["blocks"], strict=True)
                      if (job["n"], job["shape"]) == (n, shape)]
            p.need(len(blocks) == len(p.SEEDS), "incomplete group")
            yield [rec["python"], n, shape], blocks


def compare(blocks, method, ref, *fields):
    def costs(m):
        return [sum(b[m][k] for k in fields) for b in blocks]

    new, old = costs(method), costs(ref)
    gains = [x-y for x, y in zip(old, new, strict=True)]
    wins, ties = sum(v > 0 for v in gains), gains.count(0)
    return [method, ref, ms(median(new)), ms(median(old)), f"{median(old)/median(new):.5f}",
            f"{wins}/{ties}/{len(gains)-wins-ties}", ms(median(gains)), ms(max(0, -min(gains)))]


def comparisons(pin, records, mode):
    for label, blocks in groups(pin, records):
        if mode == "head":
            yield [*label, *compare(blocks, "LeanNative", "Blocks", "launch")]
            continue
        for method, previous in p.CANDIDATES.items():
            if mode == "setup":
                yield [*label, *compare(blocks, method, previous, "setup", "cleanup")]
            else:
                for ref in ("Direct", "Keys", previous):
                    yield [*label, *compare(blocks, method, ref, "launch")]


def components(pin, records):
    for label, blocks in groups(pin, records):
        for method in p.METHODS:
            yield [*label, method,
                   *(ms(median(b[method][k] for b in blocks)) for k in p.CLOCKS)]


def report(pin, records):
    p.need(set(records) == set(p.BUILDS), "both builds required")
    yield "# First answer with two new local helpers"
    yield ""
    yield ("Seven methods ran on 28 catalogue inputs per build, each in a fresh process. "
           "All observations here come from this [registered study](PLAN.md). Every input "
           "row is distinct. Shared has 16 labels for 256 rows and 128 labels for 131072 "
           "rows. Unique keeps one label per row.")
    yield ""
    yield ("**Blocks** is the experimental standalone Python file. File is the earlier "
           "portable file. **LeanNative** verifies the native wheel and writes only the "
           "extension to disk. Native extracts three files from the same wheel. Zip uses "
           "the portable wheel. Direct evaluates both functions on every row. Keys builds a "
           "dictionary of prepared labels, normalizes each distinct label and restores order.")
    yield ""
    yield ("Launch includes process creation, reading the input, loading code, all launcher "
           "verification, computing the entire reply and required native cleanup. Files are "
           "already local and trusted. No installation was needed. Operating-system caches "
           "may be warm. Results on these jobs and builds need separate confirmation elsewhere.")
    yield ""
    yield f"Wheel source revision `{pin['revision']}`. Registration digest `{p.stamp(pin)}`."
    yield ""
    for py in p.BUILDS:
        r = records[py]
        yield f"- CPython {r['python']} on macOS {r['macos']} arm64."
    yield ""
    yield "## Primary launch comparisons"
    yield ""
    yield ("Each row uses seven matched jobs. Times are medians in ms. Ratio divides the "
           "reference median by the method median. Above one favors the method. W/T/L "
           "counts the method’s paired wins, ties and losses. Saved is the median of "
           "reference minus method on matching jobs. Negative values indicate a delay. "
           "Loss is the largest positive delay or zero when the method never lost. "
           "All calculations use raw nanoseconds before rounding.")
    yield ""
    head = HEADER + ["Reference", "Method ms", "Ref ms", "Ratio", "W/T/L", "Saved ms", "Loss ms"]
    yield from table(head, comparisons(pin, records, "launch"))
    yield "## Launch with LeanNative against Blocks"
    yield ""
    yield from table(head, comparisons(pin, records, "head"))
    yield "## Setup and cleanup against each predecessor"
    yield ""
    yield ("Add setup and cleanup within each launch before computing medians. These intervals "
           "cover loading the selected helper through map entry and any return through "
           "native cleanup. They exclude the interpreter, common input handling and "
           "the map call itself. Lazy imports inside that call count toward compute.")
    yield ""
    yield from table(head, comparisons(pin, records, "setup"))
    yield "## All seven methods"
    yield ""
    yield ("Each column is an independent median in ms. Startup is time to the first "
           "worker signal and may overlap reading. Read includes the common Unicode import. "
           "Inner spans setup, compute and cleanup. Launch includes all those activities. "
           "Adding the columns would double count time.")
    yield ""
    yield from table(HEADER + [k.title() for k in p.CLOCKS], components(pin, records))


if __name__ == "__main__":
    # Retain the original two-record CLI, exact byte check and exclusive output creation.
    render.p, render.report = p, report
    render.main()
