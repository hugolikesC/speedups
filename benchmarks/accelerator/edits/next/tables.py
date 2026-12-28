"""Render the paired study from two locally verified records."""
from fractions import Fraction
from math import exp, fsum, log, prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study as s


def twice(job, method, metric=0):
    scored = sorted(pair[metric] for pair in job["ns"][method][1:])
    return scored[4] + scored[5]


def compare(jobs, refs, method, metric=0):
    return [(key, min(twice(job, ref, metric) for ref in refs), twice(job, method, metric))
            for key, job in jobs.items()]


def gates(rows):
    """Exact unrounded GM, total and worst-stream thresholds."""
    s.need(bool(rows), "empty threshold test")
    return {
        "GM": prod(5 * a for _, a, _ in rows) >= prod(6 * b for _, _, b in rows),
        "sum": sum(5 * a for _, a, _ in rows) >= sum(6 * b for _, _, b in rows),
        "floor": all(5 * a >= 4 * b for _, a, b in rows),
    }


def ms(value):
    return f"{value / 2000000:.4f}"


def relative(a, b):
    return f"{a / b:.3f}× " + ("win" if a > b else "tie" if a == b else "loss")


def summary(jobs, metric):
    text = [
        "| Method | Reference | Wins / ties / losses | GM | Worst | Ref sum ms | Method sum ms | Ratio of sums |",
        "|---|---|---:|---:|---|---:|---:|---:|",
    ]
    for a, b, old, py, c in s.GROUPS.values():
        for method in (old, py, c):
            for refs in ([(a, b)] if method == old else [(old,), (a, b)]):
                rows = compare(jobs, refs, method, metric)
                ratios = [(Fraction(x, y), key) for key, x, y in rows]
                worst, key = min(ratios)
                gm = exp(fsum(log(r) for r, _ in ratios) / len(rows))
                w, t = sum(r > 1 for r, _ in ratios), sum(r == 1 for r, _ in ratios)
                ref = sum(x for _, x, _ in rows)
                actual = sum(y for _, _, y in rows)
                label = old if len(refs) == 1 else f"Faster of {a}, {b}"
                text.append(f"| {method} | {label} | {w} / {t} / {len(rows)-w-t} | {gm:.3f}× | "
                            f"{float(worst):.3f}× {key} | {ms(ref)} | {ms(actual)} | {ref/actual:.3f}× |")
    return text


def details(jobs, group, keys):
    a, b, old, py, c = s.GROUPS[group]
    text = [
        f"| Task / seed | {a} | {b} | {old} | Python | Native | Python vs old | "
        "Native vs old | Python vs faster control | Native vs faster control |",
        "|---|---:|---:|---:|---:|---:|---|---|---|---|",
    ]
    for key in keys:
        x, y, u, v, w = [twice(jobs[key], method) for method in (a, b, old, py, c)]
        text.append(f"| {key} | {ms(x)} | {ms(y)} | {ms(u)} | {ms(v)} | {ms(w)} | "
                    f"{relative(u,v)} | {relative(u,w)} | {relative(min(x,y),v)} | {relative(min(x,y),w)} |")
    return text


def render(records):
    checked = [s.verify(r) for r in records]
    byver = {r["runtime"]["python"].rsplit(".", 1)[0]: r for r in checked}
    s.need(len(checked) == 2 and set(byver) == {"3.13", "3.15"}, "need both runtime versions")
    systems = {(r["runtime"]["os"], r["runtime"]["machine"]) for r in checked}
    s.need(len(systems) == 1, "different platforms")
    system, machine = systems.pop()
    keys = [f"{name}/{seed}" for name in s.prior.scenarios.TASKS for seed in s.SEEDS]
    text = [
        "# Checked ordered reductions on two fresh seeds", "",
        f"The [plan](PLAN.md) compares {len(keys)} streams per runtime on {system} {machine}. "
        "Each interface has its own controls and original package path. A ratio above one "
        "favors the named method. The comparison uses reference time divided by method time. "
        "The faster control is chosen in hindsight for each stream and metric.", "",
        "## Upgrade criteria", "",
        "Each backend must clear every complete-stream row against the original. "
        "The minimum geometric mean and ratio of summed medians are both 1.20×. "
        "Every individual ratio must be at least 0.80×. Decisions use exact unrounded arithmetic.", "",
        "| Backend | 3.13 snapshots | 3.13 splices | 3.15 snapshots | 3.15 splices | Overall |",
        "|---|---|---|---|---|---|",
    ]
    for label, i in (("Python", 3), ("Native", 4)):
        decisions = []
        for version in sorted(byver):
            for group in s.GROUPS.values():
                results = gates(compare(byver[version]["jobs"], [group[2]], group[i]))
                misses = [k for k, ok in results.items() if not ok]
                decisions.append("pass" if not misses else "failed " + ", ".join(misses))
        result = "pass" if all(x == "pass" for x in decisions) else "fail"
        text.append(f"| {label} | " + " | ".join(decisions) + f" | {result} |")
    text.extend(["", "A qualifying upgrade can still lose to a simpler control. "
                 "GM gives equal weight to each stream. Sums give greater weight to costly streams. "
                 "The per-stream tables report complete medians in milliseconds. "
                 "Timings include construction through release and every reply. "
                 "Input preparation, compiler invocation and native loading are outside the clock.", ""])
    for version in sorted(byver):
        record = byver[version]
        jobs = record["jobs"]
        text.extend([
            "## CPython " + record["runtime"]["python"], "",
            "### Complete streams", "", *summary(jobs, 0), "",
            "### Setup through the first retained answer", "", *summary(jobs, 1), "",
            "### Complete snapshots", "", *details(jobs, "snapshots", keys), "",
            "### Explicit splices", "", *details(jobs, "splices", keys), "",
        ])
    text.extend([
        "## Work across complete streams", "",
        "Cells show projections / merges. Python and native candidate counts agree "
        "on both builds. Full items gives the sum of all snapshot lengths. "
        "These counts exclude validation and allocation costs.", "",
        "| Task / seed | Answers | Full items | Old snapshots | New snapshots | Old splices | New splices |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for key in keys:
        row = checked[0]["jobs"][key]
        w = row["work"]
        metrics = [w[m] for g in s.GROUPS.values() for m in g[2:4]]
        counts = " | ".join(f"{m['projected']:,} / {m['merges']:,}" for m in metrics)
        text.append(f"| {key} | {row['answers']} | {w['Full']['full_items']:,} | {counts} |")
    text.extend(["", "The generators were known. New seeds vary the records within these designs. "
                 "The results apply to the tested workloads and machine. A caller who only has "
                 "snapshots would need to discover edits before using the splice interface."])
    return "\n".join(text)


if __name__ == "__main__":
    paths = list(map(Path, sys.argv[1:])) or [HERE / "py313.json", HERE / "py315.json"]
    print(render([s.prior.read(path) for path in paths]))
