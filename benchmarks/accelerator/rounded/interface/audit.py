"""Verify every observation and regenerate the public Python comparison."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from timeit_app import GROUPS, SIZES, model, replay


def stats(records, size, method):
    rows = [records[key, size] for key in model.NAMES]
    value = sum(row[method] for row in rows) / len(rows)
    if size == 10**15:
        return value, None, None, None, None, None, None, None
    base = sum(row["Loop"] for row in rows) / len(rows)
    ratios = [row["Loop"]/row[method] for row in rows]
    wins = sum(r > 1 for r in ratios)
    ties = sum(r == 1 for r in ratios)
    return value, base, base/value, wins, ties, len(rows)-wins-ties, min(ratios), max(ratios)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    data = {(g, t): replay(g, t) for g in GROUPS for t in (1, 2)}
    fn = [stats(data["call", t], 200000, "Source") for t in (1, 2)]
    typed = [stats(data["call", t], 200000, "Typed") for t in (1, 2)]
    launch = [stats(data["launch", t], 200000, "Source") for t in (1, 2)]
    passed = all(a[2] >= 25 for a in fn) and all(a[0] <= 0.9*a[1] for a in launch)

    def ratios(rows):
        return f"{rows[0][2]:,.3f}× and {rows[1][2]:,.3f}×"

    lines = [
        "# What remains after parsing and startup?", "",
        "[Plan](PLAN.md) · [Public methods](../../../../docs/rounded.md) · [Observations](measurements) · [Replay](audit.py)", "",
        f"The checked source method {'met' if passed else 'missed'} the joint target. At 200,000 positions, "
        f"the application loops took {ratios(typed)} as long as the typed calculation and {ratios(fn)} as long "
        f"as the source calculation in a running interpreter. In new processes the loops took {ratios(launch)} "
        "as long as the source method. Compare the eight-position rows before using either route for a short input.", "",
        "Each row covers 24 applications. Times are means of per-application medians. Ratios divide the sum of loop "
        "medians by the sum for the named method. A value above one favors the method. No loop ran at 10¹⁵. "
        "The two passes used CPython 3.13 and 3.15 on one Apple Silicon Mac. Job and method orders reverse on pass two.", "",
    ]
    for group in GROUPS:
        unit, factor = ("µs", 1000) if group == "call" else ("ms", 10**6)
        title = "One checked call" if group == "call" else "One complete launch"
        info = ("Start with the same parameter dictionary. Typed includes the application's conversion to coefficients. "
                "Source includes reading the expression. Each method computes the exact answer from scratch. "
                "Imports and parameter generation are outside the clock." if group == "call" else
                "Run each script from a new isolated interpreter with a private empty bytecode directory and writes disabled. "
                "Include launch, imports, reading a prepared JSON file, calculation, capture and exit. Exclude installation, "
                "preparing the files and checking the answer. Input files and executable code may still be cached by the OS.")
        lines.extend([f"## {title}", "", info, "",
                      f"| Pass | Positions | Method | Loop {unit} | Method {unit} | Ratio | Wins | Ties | Losses | Low | High |",
                      "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for t in (1, 2):
            for size in SIZES:
                for method in ("Typed", "Source"):
                    row = stats(data[group, t], size, method)
                    value, cost, ratio, wins, ties, losses, lo, hi = row
                    label = "10¹⁵" if size == 10**15 else f"{size:,}"
                    start = f"| {t} | {label} | {method} | "
                    if cost is None:
                        lines.append(start + f"— | {value/factor:,.3f} | — | — | — | — | — | — |")
                    else:
                        lines.append(start + f"{cost/factor:,.3f} | {value/factor:,.3f} | {ratio:,.3f}× | "
                                     f"{wins} | {ties} | {losses} | {lo:,.3f}× | {hi:,.3f}× |")
        lines.append("")

    for group in GROUPS:
        lines.extend([f"## Individual ratios for each {group}", "",
                      "Each entry gives pass one and pass two. Both use the application loop as the control.", "",
                      "| Application | Typed 8 | Source 8 | Typed 200,000 | Source 200,000 |",
                      "| --- | ---: | ---: | ---: | ---: |"])
        for key in model.NAMES:
            cells = []
            for n in SIZES[:2]:
                for method in ("Typed", "Source"):
                    values = [data[group, t][key, n] for t in (1, 2)]
                    cells.append(" / ".join(f"{v['Loop']/v[method]:,.3f}×" for v in values))
            lines.append(f"| [{key}](../forms/{key}/workload.py) | " + " | ".join(cells) + " |")
        lines.append("")
    counts = {g: sum(len(v) for t in (1, 2) for v in data[g, t].values())*GROUPS[g] for g in GROUPS}
    assert counts == {"call": 3456, "launch": 1152}
    lines.extend(["All 3,456 in-process observations and 1,152 fresh interpreter launches matched the exact answer. "
                  "Stored fingerprints bind each job to its parameter bytes, expected result and generated scripts. "
                  "The [study against tailored solvers](../RESULTS.md) uses different inputs and starts after converting the parameters."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "report"))
    if parser.parse_args().mode == "report":
        print(report(), end="")
    else:
        assert report().encode("utf-8") == (HERE / "RESULTS.md").read_bytes()
        print("Verified the dictionary and command observations")
