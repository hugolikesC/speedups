"""Reproduce the width sweep tables from registered timings."""
import argparse
from pathlib import Path
import runpy
from statistics import median
from types import SimpleNamespace

here = Path(__file__).resolve().parent
d = SimpleNamespace(**runpy.run_path(str(here / "driver.py")))


def stats(samples, group, sizes):
    rows = [r for (g, code, k), r in samples.items() if g == group and k in sizes]
    totals = {m: sum(r[m] for r in rows) for m in d.METHODS}
    best = min(d.CONTROLS, key=totals.get)
    count = sum(r["Width"] < r[best] for r in rows)
    passed = 10 * totals[best] >= 11 * totals["Width"]
    return totals, best, count, len(rows), passed


def report():
    plan, raw = d.verify()
    samples = {v: {job: {m: median(seq) for m, seq in times.items()}
                   for job, times in raw[v].items()} for v in d.BUILDS}
    verdict = all(stats(t, "New", d.MID)[-1] for t in samples.values())
    out = [
        "# What changes between a short list and all rows?",
        "",
        "[Decision and workloads](PLAN.md) · [Locked answers](jobs.json) · "
        "[3.13 observations](py313.json) · [3.15 observations](py315.json)",
        "",
        "**Width " + ("met" if verdict else "missed") + " the combined target.** "
        "The best single control must take at least 1.10 times as long as Width "
        "across the eight intermediate limits on the 18 new applications on each build. "
        "The other 99 applications form a separate diagnostic.",
        "",
        f"All {2*d.PER_BUILD:,} calls returned the required original objects in order. "
        "Each application uses the same 4,096 input records at every limit. "
        "Each cell sums one median of ten calls per application and limit, "
        "then converts nanoseconds to milliseconds. Rows, bound methods and external "
        "getters were ready. The timer includes the complete returned tuple. "
        "No installation, imports or process startup are timed.",
        "",
        "Best means the fastest control across that row. The first ratio divides "
        "its time by Width. The next divides its time by Automatic. A ratio above "
        "one favors the denominator. Wins compare Width with the fixed control "
        "shown for that row. The eight-limit subtotal selects its own single control.",
    ]
    for group in ("New", "Prior"):
        for v in d.BUILDS:
            s = samples[v]
            which = "18 independent" if group == "New" else "99 familiar"
            version = d.read(f"modules{v}.json")["wheel"]["python"]
            out.extend(["", f"## {which} domains on CPython {version}", "",
                        "| Limit | Automatic | Columns | Getters | Sort | Width | Best | Best ÷ Width | Best ÷ Automatic | Wins |",
                        "| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |"])
            for key in (*d.LIMITS, "Middle"):
                selected = d.MID if key == "Middle" else (key,)
                totals, best, wins, n, passed = stats(s, group, selected)
                fields = [str(key or "All"), *(f"{totals[m]/1e6:.5f}" for m in d.METHODS),
                          best, f"{totals[best]/totals['Width']:.4f}×",
                          f"{totals[best]/totals['Automatic']:.4f}×", f"{wins}/{n}"]
                out.append("| " + " | ".join(fields) + " |")
            out += ["", "### Each application across the eight intermediate limits", "",
                    "| Case | Primary | Distinct | Best | Best ms | Width ms | Ratio |",
                    "| --- | --- | ---: | --- | ---: | ---: | ---: |"]
            for item in plan["cases"]:
                if item["group"] != group:
                    continue
                code = item["code"]
                rows = [s[group, code, k] for k in d.MID]
                times = {m: sum(r[m] for r in rows) for m in d.METHODS}
                name = min(d.CONTROLS, key=times.get)
                title = item["title"].replace("|", " / ")
                out.append(f"| {code} · {title} | {item['primary']} | {item['distinct']} | "
                           f"{name} | {times[name]/1e6:.5f} | {times['Width']/1e6:.5f} | "
                           f"{times[name]/times['Width']:.4f}× |")
    out.extend(["", "The per-application tables allow a different fixed method per application. "
                "This is a stricter comparison than the main total. Neither table estimates "
                "a universal best limit. The two Python versions ran on one host."])
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    target = parser.parse_args().check
    data = report()
    if target:
        assert target.read_bytes() == data.encode()
    else:
        print(data, end="")
