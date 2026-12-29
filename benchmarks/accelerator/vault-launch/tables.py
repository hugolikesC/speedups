"""Render a reproducible Markdown report from the locked observations."""
import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d


def stats(times):
    if not times:
        return "—"
    return (f"{median(times)/1e6:.3f} "
            f"({min(times)/1e6:.3f}–{max(times)/1e6:.3f})")


def ratio(values):
    if not values:
        return ["—", "—", "—"]
    wins = sum(r > 1 for r in values)
    ties = sum(r == 1 for r in values)
    return [f"{float(median(values)):.5f}",
            f"{float(min(values)):.5f}–{float(max(values)):.5f}",
            f"{wins}/{ties}/{len(values)-wins-ties}"]


def render(records):
    text = {
        "win": "Native beat both controls by paired median on the extracted folder on both builds.",
        "miss": "Native missed at least one of the four required comparisons on the extracted folder.",
        "inconclusive": "An incomplete primary comparison left the result inconclusive.",
    }[d.decision(records)]
    lines = ["# A heading index from launch to exit", "", "**" + text + "**", "",
             "This is a standalone Python job on a clean [Speedups Galaxy vault]"
             "(https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0). "
             "The measurements cover launching the interpreter, importing the code, reading "
             "the requested files, creating the index, writing every result and exiting. "
             "They do not measure Obsidian. All methods use installed files and can benefit "
             "from operating system caches. A download, installation or local build is extra.", "",
             "## Tasks", "",
             "| Task | Markdown files | UTF-8 input bytes | Headings | JSON bytes |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for name in d.TASKS:
        a = d.ANSWERS[name]
        lines.append(f"| {name} | {a['pages']:,} | {a['size']:,} | {a['headings']:,} | {a['length']:,} |")
    lines += ["", "Folder discovers and reads the extracted files. Zip works from the compressed "
              "archive directly. Both return the same ordered bytes. Home reads only the extracted "
              "starting note. All three import JSON support, which also loads the regular "
              "expression library used by Reference.", "",
              "## Measured waits", "",
              "Times are median milliseconds with minimum and maximum in parentheses. The ratios "
              "divide the control time by Native time within each of 12 rounds, then take the median. "
              "Above one favors Native. The paired median can differ from a ratio of medians. "
              "W/T/L counts faster, equal and slower Native results. A dash marks an incomplete arm.", ""]
    errors = []
    for data in records:
        py = data["runtime"]["python"]
        lines += ["### CPython " + py, "",
                  "| Task | Control | Control ms | Native ms | Paired median | Ratio range | Native W/T/L |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for task in d.TASKS:
            times, ratios = d.cell(data["rows"], task)
            for name in d.ARMS[:2]:
                lines.append("| " + " | ".join([task, name, stats(times[name]),
                             stats(times["Native"]), *ratio(ratios[name])]) + " |")
        lines.append("")
        for x in data["rows"]:
            if x["status"] not in ("ok", "skipped"):
                errors.append(f"- {py} round {x['round']} {x['task']} {x['arm']} recorded {x['status']}.")
    lines += ["## Checks and limits", ""]
    lines += errors if errors else ["All 216 launches returned the exact expected output bytes."]
    lines += ["", "The [plan](PLAN.md) fixes the primary test at four Folder medians "
              "strictly above one. The other tasks are secondary. "
              "A fixed set of files on one arm64 Mac cannot predict results on unrelated "
              "collections. See the [replay instructions](README.md) and "
              "[separate in-memory scan](../native-headings/RESULTS.md)."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--out", type=Path)
    g.add_argument("--check", type=Path)
    args = p.parse_args()
    blob = render(d.archive()[2]).encode()
    if args.out:
        with args.out.open("xb") as f:
            f.write(blob)
    else:
        d.need(blob == args.check.read_bytes(), "altered report")
        print("Verified", args.check.name)
