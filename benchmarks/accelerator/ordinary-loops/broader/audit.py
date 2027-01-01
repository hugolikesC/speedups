"""Rebuild the broader loop study from both recorded passes."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

if not __debug__:
    raise RuntimeError("enable assertions")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure

PAIRS = (("original", "first", "O/W"), ("original", "specialist", "O/S"),
         ("first", "specialist", "W/S"))
MODES = (("launch", "Fresh launch"), ("call", "In memory"))


def outcome(rows, a, b):
    if all(10 * row[a] >= 11 * row[b] for row in rows):
        return "win"
    if all(10 * row[b] >= 11 * row[a] for row in rows):
        return "loss"
    return "mixed"


def summary(rows, a, b):
    ratios = [row[a] / row[b] for row in rows]
    total = sum(row[a] for row in rows) / sum(row[b] for row in rows)
    return f"{total:.3f}× / {median(ratios):.3f}×"


def job_link(name):
    return f"[{name}](applications/{name}/workload.py)"


def report():
    (h1, t1), (h2, t2) = map(measure.replay, (1, 2))
    assert measure.LENGTHS == (64, 100000) and len(set(measure.NAMES)) == 24
    assert measure.BLOCKS == 3 and measure.METHODS == ("original", "first", "specialist")
    assert measure.SETTINGS == ("call", "launch")
    groups = {}
    for mode, label in MODES:
        for size in measure.LENGTHS:
            jobs = {}
            for name in measure.NAMES:
                pair = tuple(t[mode, name, size] for t in (t1, t2))
                for turn, row in enumerate(pair, 1):
                    expected = "rounded" if size == 100000 and (
                        name == "R" or (turn == 2 and name == "BH")) else "original"
                    assert row["route"] == expected, (turn, mode, size, name)
                jobs[name] = pair
            groups[label, size] = jobs

    lines = [
        "# How often did a shortcut apply?", "",
        "[Plan](PLAN.md) · [Checks](check.py) · [Runner](measure.py) · "
        "[Pass 1](measurements/broad-1.jsonl) · [Pass 2](measurements/broad-2.jsonl) · "
        "[Report code](audit.py)", "",
        f"Only 1 of 24 tasks used a shortcut on both sets of large inputs. "
        f"Task {job_link('R')} counts occupied spaces over successive days at a market. "
        f"Task {job_link('BH')} measures how far a moving carriage strays from its path. "
        "It took the shortcut only on pass 2. Both used the rounded calculation. "
        "At size 64 every task ran its original code after analysis.", "",
        "## Time and coverage", "",
        "O is the original function, W the wrapper including analysis, and S a specialist written "
        "for that task. Each time is the mean of 24 task medians in milliseconds. Each median "
        "uses three observations. The route describes the wrapper's choice.", "",
        "| Setting | Size | Pass | O ms | W ms | S ms | Rounded | Original |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    comparisons = []
    counts = []
    details = []
    for (label, size), jobs in groups.items():
        for turn, rows in enumerate(zip(*jobs.values()), 1):
            prefix = f"| {label} | {size:,} | {turn} | "
            times = " | ".join(f"{sum(r[k] for r in rows) / len(rows) / 1e6:.6f}"
                               for k in measure.METHODS)
            used = sum(r["route"] == "rounded" for r in rows)
            lines.append(f"{prefix}{times} | {used} | {len(rows)-used} |")
            comparisons.append(prefix + " | ".join(summary(rows, a, b) for a, b, _ in PAIRS) + " |")
        for a, b, title in PAIRS:
            results = [outcome(pair, a, b) for pair in jobs.values()]
            counts.append(f"| {label} | {size:,} | {title} | {results.count('win')} | "
                          f"{results.count('mixed')} | {results.count('loss')} |")
        details += ["", f"### {label} at {size:,}", "",
                    "| Task | Specialist | Route | O ms | W ms | S ms | O/W | O/S | W/S |",
                    "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for name, pair in jobs.items():
            cells = [job_link(name), f"[Code](specialists/{name}/specialist.py)"]
            cells.append(" / ".join(r["route"] for r in pair))
            for key in measure.METHODS:
                cells.append(" / ".join(f"{r[key]/1e6:.6f}" for r in pair))
            for a, b, _ in PAIRS:
                values = " / ".join(f"{r[a]/r[b]:.3f}×" for r in pair)
                cells.append(f"{values} ({outcome(pair, a, b)})")
            details.append("| " + " | ".join(cells) + " |")
    lines += ["", "## How the methods compare", "",
              "Each cell gives the ratio of summed task medians followed by the median of the "
              "24 individual ratios. The first gives more weight to long tasks. The second gives "
              "each task equal weight. Above one favors the denominator. For example, W/S above "
              "one favors the specialist. Each comparison uses the recorded times directly.", "",
              "| Setting | Size | Pass | O/W | O/S | W/S |",
              "| --- | ---: | ---: | ---: | ---: | ---: |", *comparisons, "",
              "## Tasks clearing the 10% margin", "",
              "A win means the numerator took at least 1.10 times as long as the denominator "
              "on both passes. A loss requires the same margin in reverse on both. Mixed covers "
              "everything else, including ties. Counts use unrounded times.", "",
              "| Setting | Size | Ratio | Wins | Mixed | Losses |",
              "| --- | ---: | --- | ---: | ---: | ---: |", *counts, "",
              "## What the clock includes", "",
              "Each pass contains 432 fresh launches and 432 in-memory calls. Each setting covers "
              "24 tasks at two sizes with three methods and three trials. Input generation stayed "
              "outside both clocks. In memory the modules were available and each wrapper trial "
              "built a new wrapper before calling it.", "",
              "Fresh launches include startup, module imports, reading the same JSON, printing the "
              "integer and exiting. Only W imports the accelerator. The original modules can also "
              "import tools for generating test data. For example, the [temperature workload]"
              "(applications/D/workload.py) imports Random from Python’s random module. Its "
              "[specialist](specialists/D/specialist.py) omits that import. Such startup differences "
              "also contribute to the measured gap. Bytecode was prepared and files could stay cached.", "",
              f"Both passes ran on Apple Silicon under macOS. Pass 1 used Python {h1['python']} "
              f"and seed {h1['seed']}. Pass 2 used Python {h2['python']} and seed {h2['seed']} "
              "and reversed the task and method orders. These changes make it hard to isolate "
              "the cause of a difference between passes.", "",
              "The project chose these examples and explored eligibility before timing. "
              "Coverage here cannot predict the fraction of functions in another project that "
              "would benefit. A hand-written specialist shows what was possible with knowledge "
              "of one problem. The wrapper had no way to select those specialists.", "",
              "## Reproduction", "",
              "Run these checks from this directory in a trusted checkout. Replay rebuilds inputs, "
              "checks source and input hashes, answers, routes and record order, then groups "
              "the stored observations without timing new runs.", "",
              "~~~sh", "python3 -IBS -bb check.py", "python3 -IBS -bb audit.py report",
              "python3 -IBS -bb audit.py verify", "~~~", "",
              "For independent measurements set PY313 and PY315 to the interpreter paths for "
              "the versions above. These commands leave the published records intact.", "",
              "~~~sh", 'work=$(mktemp -d)',
              '"$PY313" -IBS -bb measure.py --turn 1 --dest "$work/broad-1.jsonl"',
              '"$PY315" -IBS -bb measure.py --turn 2 --dest "$work/broad-2.jsonl"', "~~~", "",
              "## Individual tasks", "",
              "Each pair shows pass 1 followed by pass 2. The task links open the original "
              "functions. The last three columns include the two-pass decision.", *details]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("report", "verify"))
    action = parser.parse_args().action
    data = report().encode("utf-8")
    if action == "report":
        sys.stdout.buffer.write(data)
    else:
        assert data == (HERE / "RESULTS.md").read_bytes()
        print("Verified 864 calls and 864 launches")
