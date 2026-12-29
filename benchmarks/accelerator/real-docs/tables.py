"""Regenerate the Markdown inventory and comparison tables entirely offline."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import need
import protocol as p


def grid(header, rows):
    fields = header.split("|")
    yield "| " + " | ".join(fields) + " |"
    yield "| " + " | ".join(["---"]*len(fields)) + " |"
    for row in rows:
        need(len(row) == len(fields), "table shape")
        yield "| " + " | ".join(str(v).replace("|", "\\|") for v in row) + " |"
    yield ""


def inventory(lock):
    audit = lock["audit"]
    c = audit["counts"]
    yield "# Markdown link and heading audit"
    yield ""
    yield (f"The [pinned corpus](corpus.json) contains {c['files']:,} Markdown files "
           f"({c['bytes']:,} UTF-8 bytes), {c['headings']:,} headings and {c['fences']:,} fenced "
           "examples. The [plan](PLAN.md) defines the grammar and exclusions.")
    yield ""
    yield from grid("Inline matches|Count", (
        (label, f"{c['kinds'][field]:,}") for field, label in (
            ("external", "External or absolute"), ("other", "Other destinations"),
            ("file", "Explicit Markdown files"), ("directory", "Directory links"),
            ("self", "Same-page fragments"))))
    yield (f"Of {c['matched']:,} matched inline links, {c['candidates']:,} qualify for local lookup. "
           f"{c['unresolved']:,} have no tracked Markdown target. "
           f"{c['headingless_targets']:,} resolved pages have empty heading lists and stay in both tasks.")
    yield ""
    yield from grid("Task|Records|Distinct records|Sources|Literals|Source-target pairs|Targets|"
                    "Bytes over occurrences|Returned headings", (
        [case, *(f"{r[k]:,}" for k in ("rows", "distinct_inputs", "sources", "literals",
                                       "source_targets", "targets", "target_bytes", "heading_rows"))]
        for case in p.CASES for r in [audit["cases"][case]]))
    yield ("Each distinct target contributes its complete text size once per occurrence in the bytes "
           "column. This describes the input to direct scanning. The [registration](registration.json) "
           "retains every candidate span, normalized path and the ordered-answer digests.")
    yield ""
    yield "## Excluded directories"
    yield ""
    yield ("These directory links lack a tracked README.md at the resolved path. A directory can "
           "still be a valid destination. Positions count Unicode characters from zero and exclude the end.")
    yield ""
    missing = [r for r in audit["spans"] if r[5] not in audit["targets"]]
    yield from grid("Source|Links without a Markdown index", (
        [f"`{name}`", n] for name, n in sorted(Counter(r[0] for r in missing).items())))
    yield from grid("Source|Ordinal|Start|End|Literal destination", (
        [f"`{name}`", idx, start, end, f"`{dest}`"] for name, idx, start, end, dest, _ in missing))


def compare(ref, times):
    if not all(r["status"] == "ok" for r in ref+times):
        return ["incomplete", "—"]
    a, b = [r["ns"] for r in ref], [r["ns"] for r in times]
    wins = sum(x > y for x, y in zip(a, b, strict=True))
    tied = sum(x == y for x, y in zip(a, b))
    return [f"{median(a)/median(b):.5f}", f"{wins}/{tied}/{len(a)-wins-tied}"]


def by_method(data, case, names):
    return {method: [r for r in data["rows"] if r["case"] == case and r["method"] == method]
            for method in names}


def timing(rows):
    if not all(row["status"] == "ok" for row in rows):
        return ["incomplete"]*3
    values = [r["ns"] for r in rows]
    return [f"{fn(values)/1e6:.5f}" for fn in (min, median, max)]


def render(records, lock):
    portable = p.paired(records, lock)
    names = p.methods(portable)
    versions = [r["runtime"]["python"] for r in records]
    groups = {(version, case): by_method(record, case, names)
              for version, record in zip(versions, records) for case in p.CASES}
    yield "# First-use heading indexes on public Markdown"
    yield ""
    yield (f"Each observation ran in a fresh process on one arm64 Mac with CPython {versions[0]} "
           f"or {versions[1]}. Each method has {p.rounds(portable)} scheduled observations per task "
           "and build. The clock includes importing Speedups where applicable, path resolution and "
           "the complete returned index. Text and events were already in memory. Interpreter startup, "
           "document loading, link discovery and verification are excluded.")
    yield ""
    yield ("All retains every resolved occurrence. Unique keeps the first occurrence per normalized "
           "target. The [audit](AUDIT.md) documents the different input sizes. The [plan](PLAN.md) "
           "fixes the comparisons. Results reflect one project and can vary with machine state.")
    yield ""
    yield "## Primary comparison on All"
    yield ""
    yield ("Ratios divide the reference median by the compared method median. Above one favors the "
           "method. W/T/L counts paired wins, ties and losses of the method before rounding.")
    yield ""
    yield from grid("Python|Reference|Method|Ratio|W/T/L", (
        [v, "Direct", "Portable", *compare(groups[v, "All"]["Direct"], groups[v, "All"]["Portable"])]
        for v in versions))
    yield "## Times and control comparisons"
    yield ""
    yield ("The time columns show minimum, median and maximum in milliseconds. Dictionary uses a "
           "one-pass table. Cache wraps only the second step. Indexed also exploits repeated literal "
           "destinations within one source.")
    yield ""
    yield from grid("Python|Task|Method|Min ms|Median ms|Max ms|Direct/x|W/T/L|Dictionary/x|W/T/L|"
                    "Cache/x|W/T/L|Indexed/x|W/T/L", (
        [v, case, name, *timing(table[name]),
         *(x for ref in ("Direct", "Dictionary", "Cache", "Indexed")
           for x in (compare(table[ref], table[name]) if ref != name else ["—", "—"]))]
        for (v, case), table in groups.items() for name in names))
    yield "## Failures"
    yield ""
    failures = [(v, r) for v, data in zip(versions, records) for r in data["rows"] if r["status"] != "ok"]
    if failures:
        yield from grid("Python|Task|Round|Method|Status", (
            [v, r["case"], r["round"], r["method"], r["status"]] for v, r in failures))
    else:
        yield "All scheduled calls returned the exact complete ordered index."
        yield ""
    yield "## Individual observations"
    yield ""
    yield "Values are integer nanoseconds. Failed calls show a status instead."
    yield ""
    yield from grid("Python|Task|Method|" + "|".join(f"Round {i}" for i in range(p.rounds(portable))), (
        [v, case, name, *(r["ns"] if r["status"] == "ok" else r["status"] for r in table[name])]
        for (v, case), table in groups.items() for name in names))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--audit", action="store_true")
    cli.add_argument("--records", type=Path, nargs=2, metavar=("PY313", "PY315"))
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path)
    mode.add_argument("--check", type=Path)
    opts = cli.parse_args(argv)
    if opts.audit and opts.records:
        cli.error("the corpus audit takes no measurements")
    lock = p.registered()
    if opts.audit:
        lines = inventory(lock)
    else:
        paths = opts.records or [p.ROOT / "py313.json", p.ROOT / "py315.json"]
        lines = render([p.read(path) for path in paths], lock)
    raw = "\n".join(lines).encode("utf8")
    if opts.check:
        need(opts.check.read_bytes() == raw, "changed report")
        print("Verified", opts.check.name)
    elif opts.out:
        with opts.out.open("xb") as f:
            f.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
