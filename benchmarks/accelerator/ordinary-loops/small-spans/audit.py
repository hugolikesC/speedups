"""Regenerate the short-span tables without rerunning the clock."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and sys.argv[1:] == ["verify"]:
    from runpy import run_path
    run_path(str(HERE.parent / "release043/replay.py"))["replay"](__file__)

sys.path.insert(0, str(HERE))
import check_spans
import wider
from sample import MODES, NAMES, conditions, plan, reference, replay

VERSIONS = ("313", "315")
TURNS = (1, 2)
TITLES = {"call": "Imported", "empty": "Empty", "prepared": "Prepared",
          "span": "Relative", "near": "Near", "far": "Distant"}


def collect():
    groups = {}
    builds = {}
    for mode in MODES:
        assert [(g, n, k, o[::-1]) for g, n, k, o in reversed(plan(1, mode))] == plan(2, mode)
    for turn in TURNS:
        tags = reference(turn)
        for version in VERSIONS:
            build, data = replay(version, turn, tags)
            assert build == builds.setdefault(version, build)
            for mode in MODES:
                for group, n in conditions(mode):
                    batch = {k: data[mode, group, n, k] for k in NAMES}
                    hits = {k for k in NAMES if tags[group, n, k][-2]}
                    assert hits == {k for k in NAMES if tags[group, n, k][-3] == "original"}
                    assert hits == set(NAMES[:24 if n == 8 else 16 if n == 384 else 0])
                    groups.setdefault((mode, group, n), {})[version, turn] = (batch, hits)
    assert len(groups) == 16 and all(len(b) == 4 for b in groups.values())
    return builds, groups


def total(batch, index):
    return sum(t[index] for t in batch.values())


def ratio(batch, control):
    return total(batch, control) / total(batch, 2)


def decision(batches, control):
    controls = [(total(b, control), total(b, 2)) for b, _ in batches.values()]
    if all(10*x > 11*y for x, y in controls):
        return "Gain"
    if any(11*x < 10*y for x, y in controls):
        return "Loss flag"
    return "Mixed or small"


def interval(batches, control):
    ratios = [ratio(b, control) for b, _ in batches.values()]
    return f"{min(ratios):.4f}–{max(ratios):.4f}×"


def extremes(batch, control):
    signs = [(r[control] > r[2]) - (r[control] < r[2]) for r in batch.values()]
    counts = "/".join(str(signs.count(s)) for s in (1, 0, -1))
    worst, name = min((r[control] / r[2], k) for k, r in batch.items())
    return f"{counts} | {worst:.4f}× ({name})"


def label(key):
    mode, group, n = key
    return f"{TITLES[mode]} | {TITLES[group]} | {n:,}"


def tables(builds, groups):
    lines = [
        "# The cost of deciding to run the loop", "",
        "Each condition includes 24 programs on two Python versions, with two passes per version. "
        "Each pass uses the sum of the 24 per-program medians of three observations. "
        "Divide the control sum by the trial sum. Higher than one favours the trial. "
        "The intervals are the smallest and largest observed pass ratios.", "",
        "A gain requires a ratio above 1.10 on every pass. One pass below 1/1.10 triggers a loss flag. "
        "These tests use the sums in nanoseconds before rounding. "
        "A gain over direct execution can include work already saved by the released engine.", "",
        "| Boundary | Range | Size | Early / 24 | Direct / trial | vs direct | 0.43 / trial | vs 0.43 |",
        "| --- | --- | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    for key, batches in groups.items():
        hits = len(next(iter(batches.values()))[1])
        row = f"| {label(key)} | {hits} |"
        for j in (0, 1):
            row += f" {interval(batches, j)} | {decision(batches, j)} |"
        lines.append(row)
    lines.extend([
        "", "## Absolute times and individual results", "",
        "Direct, 0.43 and trial times are means of per-program medians in microseconds. "
        "Each count gives faster, tied and slower programs for the trial. "
        "Worst gives the smallest control/trial ratio and the workload key. "
        "Use [relative](../range-lengths/applications) or [endpoint](../plain-sums/applications) "
        "to look up a key. Near and distant are the same programs with different arguments.", "",
        "| Boundary | Range | Size | Python | Pass | Direct µs | 0.43 µs | Trial µs | Direct / trial | vs direct | Worst | 0.43 / trial | vs 0.43 | Worst |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | --- | --- |",
    ])
    for key, batches in groups.items():
        for v in VERSIONS:
            for turn in TURNS:
                batch, _ = batches[v, turn]
                row = f"| {label(key)} | {builds[v]} | {turn} |"
                for j in range(3):
                    row += f" {total(batch, j)/24000:.3f} |"
                for j in (0, 1):
                    row += f" {ratio(batch, j):.4f}× | {extremes(batch, j)} |"
                lines.append(row)
    lines.extend([
        "", "## What happened at the cutoff", "",
        "At nominal size 384 the 16 lines have exactly 384 visits, while the eight rectangles "
        "have 19 rows and 21 columns, or 399 visits. At size 385 all 24 use the full reader. "
        "These subgroups explain the combined result. They are descriptive splits.", "",
        "| Range | Size | Shape | Count | Direct / trial | 0.43 / trial |",
        "| --- | ---: | --- | ---: | ---: | ---: |",
    ])
    for (mode, group, n), batches in groups.items():
        if mode != "call" or n not in (384, 385):
            continue
        for shape, keys in (("Line", NAMES[:16]), ("Rectangle", NAMES[16:])):
            subset = {k: ({name: b[name] for name in keys}, h) for k, (b, h) in batches.items()}
            lines.append(f"| {TITLES[group]} | {n} | {shape} | {len(keys)} | "
                         f"{interval(subset, 0)} | {interval(subset, 1)} |")
    return "\n".join(lines) + "\n"


def misses(builds, groups):
    """Explain the plan calls the prototype left untouched at size eight."""
    import ast
    from sample import BASE
    text = [
        "# What still paid for planning?", "",
        "This is a descriptive split made after seeing the [wider results](WIDER.md). "
        "Each row starts with the 192 calls at nominal size eight. "
        "Keep only calls for which 0.43 would try a plan and the trial would not return early. "
        "Read the main solution from its source, then count the range calls in that function.", "",
        "Single count means exactly one range call with a single name as its argument. "
        "Two ranges counts all functions with two calls. Other collects the remainder. "
        "The last column divides the 0.43 time of the single-count group by the full 0.43 time "
        "of all 192 calls. This includes the work of the functions themselves. "
        "It does not predict the time a better decision could save.", "",
        "| Python | Pass | Still analysed | Single count | Two ranges | Other | Single count share |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for v in VERSIONS:
        for turn in TURNS:
            batch = groups["All", 8, v, turn]
            single = pair = other = cost = 0
            for (g, k), (values, old, hit, _) in batch.items():
                if old != "plan" or hit:
                    continue
                path = BASE / wider.SETS[g] / k / "workload.py"
                module = ast.parse(path.read_bytes())
                fn, = [x for x in module.body if isinstance(x, ast.FunctionDef) and x.name == "total"]
                calls = [x for x in ast.walk(fn) if isinstance(x, ast.Call)
                         and isinstance(x.func, ast.Name) and x.func.id == "range"]
                if (len(calls) == 1 and len(calls[0].args) == 1
                        and isinstance(calls[0].args[0], ast.Name)):
                    single += 1
                    cost += values[1]
                elif len(calls) == 2:
                    pair += 1
                else:
                    other += 1
            share = cost/wider.total(batch, 1)
            text.append(f"| {builds[v]} | {turn} | {single+pair+other} | {single} | "
                        f"{pair} | {other} | {share:.2%} |")
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "write"))
    args = parser.parse_args()
    check_spans.checks()
    report = tables(*collect())
    target = HERE / "TABLES.md"
    if args.action == "write":
        target.write_text(report, encoding="utf-8")
    else:
        assert report == target.read_text(encoding="utf-8")
    data = wider.read()
    for name, content in (("WIDER.md", wider.lines(*data)), ("MISSES.md", misses(*data))):
        path = HERE / name
        if args.action == "write":
            path.write_text(content, encoding="utf-8")
        else:
            assert path.read_text(encoding="utf-8") == content
    print("Verified 41,472 additional calls on 192 programs")
    print("Verified 10,368 imported calls and 3,456 fresh launches")
