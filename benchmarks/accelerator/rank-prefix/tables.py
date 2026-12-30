"""Reproduce the independent prefix tables without a compiler."""
import argparse
from pathlib import Path
import runpy
from statistics import median
from types import SimpleNamespace

d = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("driver.py"))))


def score(rows):
    sums = {m:sum(row[m] for row in rows) for m in d.METHODS}
    best = min(d.CONTROLS, key=sums.get)
    return dict(total=sums, best=best, wins=sum(row["Fanout"] < row[best] for row in rows),
                count=len(rows), ratio=sums[best]/sums["Fanout"],
                passes=10*sums[best] >= 11*sums["Fanout"])


def select(plan, data):
    info = {(r["group"], r["code"]):r for r in plan["cases"]}
    out = []
    for (n, code, k), times in data.items():
        label = d.LABELS[d.limits(n).index(k)]
        item = info[n, code]
        entry = dict(size=n, code=code, limit=label, kind=item["primary"],
                     middle=k not in (16, None), title=item["title"])
        entry.update({m:median(ns) for m, ns in times.items()})
        out.append(entry)
    assert len(out) == 504 and sum(e["middle"] for e in out) == 360
    return out


def report():
    plan, raw = d.verify()
    all_data = {v:select(plan, data) for v, data in raw.items()}
    primary = {v:[row for row in rows if row["middle"]] for v, rows in all_data.items()}
    passed = all(score(rows)["passes"] for rows in primary.values())
    out = [
        "# Partial ranking by key prefix",
        "",
        "[Plan](PLAN.md) · [Frozen orders and schedules](jobs.json) · "
        "[3.13 calls](py313.json) · [3.15 calls](py315.json)",
        "",
        "**Fanout " + ("met" if passed else "missed") +
        " the combined target.** A pass requires 1.10× against the fastest single "
        "control on each build across the five intermediate limits at three input "
        "sizes in all 24 applications.",
        "",
        f"Every one of {2*d.PER_BUILD:,} timed calls returned the required original "
        "rows in order. Time in milliseconds sums per-job medians of twelve calls. "
        "Inputs and methods were ready in memory. The output tuple is included. "
        "Import, setup and launch are excluded. Each row chooses its own best fixed "
        "control. The ratio divides that control’s time by Fanout’s time. Wins count "
        "jobs where Fanout was faster than that control. Only the first row of "
        "each build decides the result.",
    ]
    for v, rows in all_data.items():
        main = primary[v]
        name = d.read(f"modules{v}.json")["earlier"]["wheel"]["python"]
        out += ["", f"## CPython {name}", "",
                "| Group | " + " | ".join(d.METHODS) + " | Best | Ratio | Wins |",
                "| --- | " + "---: | " * len(d.METHODS) + "--- | ---: | ---: |"]

        def line(label, group):
            x = score(group)
            cells = [label, *(f"{x['total'][m]/1e6:.5f}" for m in d.METHODS), x["best"],
                     f"{x['ratio']:.4f}×", f"{x['wins']}/{x['count']}"]
            out.append("| " + " | ".join(cells) + " |")

        line("Combined", main)
        for kind in ("int", "str", "bytes"):
            line(kind, [r for r in main if r["kind"] == kind])
        for n in d.SIZES:
            line(f"{n:,} rows", [r for r in main if r["size"] == n])
        for label in d.LABELS:
            line("Limit " + label, [r for r in rows if r["limit"] == label])
        out += ["", "### Each application across sizes and intermediate limits", "",
                "| Case | Primary | Best | Best ms | Fanout ms | Ratio | Wins |",
                "| --- | --- | --- | ---: | ---: | ---: | ---: |"]
        for code in d.apps.CASES:
            group = [e for e in main if e["code"] == code]
            assert len(group) == 15
            r = score(group)
            control = r["best"]
            item = group[0]
            title = item["title"].replace("|", " / ")
            out.append(f"| {code} · {title} | {item['kind']} | {control} | "
                       f"{r['total'][control]/1e6:.5f} | {r['total']['Fanout']/1e6:.5f} | "
                       f"{r['ratio']:.4f}× | {r['wins']}/{r['count']} |")
    out.extend(["", "The diagnostic limits of 16 and all rows do not contribute to the "
                "combined, size, type or application rows. Neither diagnostic can change "
                "the decision. The two builds use one computer."])
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    opt = parser.parse_args()
    body = report()
    if opt.check:
        assert body.encode() == opt.check.read_bytes()
    else:
        print(body, end="")
