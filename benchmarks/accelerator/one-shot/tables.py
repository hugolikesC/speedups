"""Report every comparison, including the losses, from a validated run pair."""
import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d


def stats(values):
    if not values:
        return "—"
    return (f"{median(values)/1e6:.3f} "
            f"({min(values)/1e6:.3f}–{max(values)/1e6:.3f})")


def comparison(ratios, primary):
    if not ratios:
        return ["—"] * 4
    w = sum(x > 1 for x in ratios)
    t = sum(x == 1 for x in ratios)
    verdict = ("pass" if d.passed(ratios) else "miss") if primary else "secondary"
    return [f"{float(median(ratios)):.4f}",
            f"{float(min(ratios)):.4f}–{float(max(ratios)):.4f}",
            f"{w}/{t}/{len(ratios)-w-t}", verdict]


def render(reg, build, records):
    result, misses = d.outcome(records)
    verdict = {
        "win": "Command met all 16 required comparisons.",
        "miss": "Command missed the practical win criterion.",
        "inconclusive": "An incomplete primary comparison made the result inconclusive."
    }[result]
    lines = ["# Indexing Markdown from process launch through exit", "", "**"+verdict+"**", "",
             "Command is a prebuilt standalone Go executable. It reads the inputs, scans "
             "headings, writes the complete JSON answer and exits. The four controls are "
             "separate Python commands. Native includes a prebuilt C extension. Lean reduces "
             "imports and uses a dedicated output path. Both sets of comparisons use the "
             "same Go executable on one Apple Silicon Mac.", "",
             "The [plan](PLAN.md) requires a paired median of at least 1.20 and at least "
             "16 wins in 20 rounds against each control on Folder and Separate with each Python "
             "build. Each comparison must independently clear both requirements. "
             "Zip and Home are secondary."]
    if misses:
        lines += ["", "### Missed or incomplete primary comparisons", ""]
        lines += [f"- Python {py}, {task} against {arm}" for py, task, arm in misses]
    lines += ["", "## Work and setup", "",
              "| Task | Files | Input bytes | Headings | JSON bytes |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for name in d.TASKS:
        a = reg["tasks"][name]
        lines.append(f"| {name} | {a['pages']:,} | {a['size']:,} | {a['headings']:,} | {a['length']:,} |")
    lines += ["", "Folder and Zip read the same notes from the first Galaxy release. "
              "Separate uses 15 newly written templates, each rendered ten ways. "
              "It tests designed layouts. Home is one existing short note.",
              "", f"One local build took {build['ns']/1e6:.3f} ms using {build['compiler']}. "
              f"The executable contains {build['bytes']:,} bytes. The compiler can reuse local "
              "caches. Download, build, installation and staging inputs are separate from the "
              "launch cost. Filesystem caches can persist across children.", "",
              "## Matched launches", "",
              "Durations are median milliseconds with minimum and maximum in parentheses. "
              "Divide the control by Command within each round, then take the median. "
              "Ratios above one favor Command. W/T/L counts its wins, ties and losses. "
              "A dash indicates an incomplete comparison. The Command measurements for a task "
              "are reused across its four table rows.", ""]
    errors = []
    for record in records:
        py = record["runtime"]["python"]
        lines += ["### Controls on CPython " + py, "",
                  "| Task | Control | Control ms | Command ms | Paired median | Ratio range | W/T/L | Decision |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for task in d.TASKS:
            times, ratios = d.groups(record, task)
            for arm in d.PYTHON:
                lines.append("| " + " | ".join([task, arm, stats(times[arm]), stats(times["Command"]),
                             *comparison(ratios[arm], task in d.TASKS[:2])]) + " |")
        lines.append("")
        for row in record["rows"]:
            if row["status"] not in ("ok", "skipped"):
                errors.append(f"- CPython {py}, zero-based round {row['round']}, "
                              f"{row['task']}, {row['arm']} recorded {row['status']}.")
    lines += ["## Correctness and scope", ""]
    lines += errors or ["All 800 measured launches produced the complete expected output bytes."]
    lines += ["", "This comparison changes the executable, language runtime, file handling, scanner "
              "and serializer together. It does not isolate a single source of savings. "
              "The results describe a standalone heading index for this grammar, these files "
              "and this host. They say nothing directly about startup of Obsidian itself. "
              "See the [checks and reproduction steps](README.md)."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path)
    group.add_argument("--check", type=Path)
    args = parser.parse_args()
    reg, info, _, records = d.archive()
    output = render(reg, info, records).encode()
    if args.out:
        with args.out.open("xb") as f:
            f.write(output)
    else:
        d.need(output == args.check.read_bytes(), "table mismatch")
        print("Verified", args.check.name)
