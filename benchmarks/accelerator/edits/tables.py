"""Render confirmed timing records as Markdown. No clock or output files."""
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t


def twice(job, method, metric=0):
    times = sorted(pair[metric] for pair in job["ns"][method][1:])
    return times[2] + times[3]


def ms(n):
    return f"{n / 2000000:,.4f}"


def ratios(jobs, controls, api, metric):
    rows = []
    for name, job in jobs.items():
        control = min(twice(job, m, metric) for m in controls)
        actual = twice(job, api, metric)
        rows.append((Fraction(control, actual), name, control, actual))
    return rows


def summary(jobs, metric):
    lines = [
        "| API | Comparison | Wins | Ties | Losses | GM | Worst and case | Best | "
        "Control sum ms | API sum ms | Ratio of sums |",
        "|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    for a, b, api in t.GROUPS.values():
        for label, controls in ((a, [a]), (b, [b]), ("Faster per stream", [a, b])):
            rows = ratios(jobs, controls, api, metric)
            wins = sum(x > 1 for x, *_ in rows)
            ties = sum(x == 1 for x, *_ in rows)
            losses = len(rows) - wins - ties
            gm = exp(fsum(log(x) for x, *_ in rows) / len(rows))
            worst, case = min((x, name) for x, name, *_ in rows)
            best = max(x for x, *_ in rows)
            control = sum(row[2] for row in rows)
            actual = sum(row[3] for row in rows)
            lines.append(f"| {api} | {label} | {wins} | {ties} | {losses} | {gm:.3f}× | "
                         f"{float(worst):.3f}× {case} | {float(best):.3f}× | "
                         f"{ms(control)} | {ms(actual)} | {control / actual:.3f}× |")
    return lines


def status(c, m):
    note = "win" if c > m else "tie" if c == m else "loss"
    return f"{c / m:.3f}× {note}"


def detail(jobs, keys, group):
    a, b, api = t.GROUPS[group]
    lines = [
        f"| Task and seed | {a} ms | {b} ms | {api} ms | Faster control | "
        "Complete ratio | Control first ms | API first ms | First ratio |",
        "|---|---:|---:|---:|---|---|---:|---:|---|",
    ]
    for key in keys:
        job = jobs[key]
        x, y, z = (twice(job, m) for m in (a, b, api))
        first = min(twice(job, m, 1) for m in (a, b))
        start = twice(job, api, 1)
        leader = a if x < y else b if y < x else "tie"
        lines.append(f"| {key} | {ms(x)} | {ms(y)} | {ms(z)} | {leader} | "
                     f"{status(min(x, y), z)} | {ms(first)} | {ms(start)} | {status(first, start)} |")
    return lines


def render(records):
    data = [t.verify(r) for r in records]
    versions = {r["runtime"]["python"].rsplit(".", 1)[0]: r for r in data}
    t.need(len(data) == 2 and versions.keys() == {"3.13", "3.15"}, "expected two runtime records")
    machines = {(r["runtime"]["os"], r["runtime"]["machine"]) for r in data}
    t.need(len(machines) == 1, "platform mismatch")
    system, cpu = machines.pop()
    keys = [f"{name}/{seed}" for name in t.scenarios.TASKS for seed in t.scenarios.SEEDS]
    lines = [
        "# Ordered reductions on snapshots and explicit edits", "",
        f"Each interpreter ran {len(keys)} complete streams on {system} {cpu}. "
        "Each pair of seeds represents one application. The [protocol](PLAN.md) "
        "fixes a separate comparison for each input format.", "",
        "Ratios divide a control median by the API median. Above one favors the API. "
        "Wins, ties and losses use unrounded numbers. GM weights each stream equally. "
        "The ratio of summed medians gives expensive streams more weight. The faster "
        "control is selected separately for each stream and metric with hindsight.", "",
    ]
    for release in ("3.13", "3.15"):
        record = versions[release]
        jobs = record["jobs"]
        lines.extend([
            "## CPython " + record["runtime"]["python"], "",
            "### Complete streams", "", *summary(jobs, 0), "",
            "### Setup through the first answer", "", *summary(jobs, 1), "",
            "### Complete snapshots", "", *detail(jobs, keys, "snapshots"), "",
            "### Explicit splices", "", *detail(jobs, keys, "splices"), "",
        ])
    lines.extend([
        "## Checked work per complete stream", "",
        "The two interpreters share these input and work counts. Each cell with a slash "
        "lists projection calls and merge calls. MemoFull uses built-ins for some "
        "reductions, so zero explicit merges can still require a full pass. The "
        "specialist column uses the task-specific units defined in the protocol.", "",
        "| Task and seed | Replies | Full items | Inserted | Removed | MemoFull | "
        "Snapshots | Blocks | Edits | Specialist units |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ])
    for key in keys:
        row = data[0]["jobs"][key]
        info, work = row["input"], row["work"]
        counts = " | ".join(f"{work[m]['projected']:,} / {work[m]['merges']:,}"
                            for m in ("MemoFull", "Snapshots", "Blocks", "Edits"))
        special = ", ".join(f"{n:,} {name.replace('_', ' ')}"
                            for name, n in sorted(work["Specialist"].items()))
        lines.append(f"| {key} | {info['answers']} | {info['full_items']:,} | "
                     f"{info['inserted']:,} | {info['removed']:,} | {counts} | {special} |")
    lines.extend([
        "", "Input discovery and conversion are outside this study. A caller with "
        "complete snapshots should use the snapshot results. The splice results "
        "apply when current offsets and replacements are already available. "
        "These synthetic examples on one machine support no universal speed claim."
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    paths = list(map(Path, sys.argv[1:])) or [HERE / "py313.json", HERE / "py315.json"]
    print(render([t.read(path) for path in paths]))
