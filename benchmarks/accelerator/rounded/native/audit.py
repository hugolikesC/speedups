"""Recompute all Go rankings from the exact controller schedule and problem list."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from trials import BLOCKS, GROUPS, NAMES, SIZES, replay


def portion(values, group, size=None):
    part = [r for (g, key, n), r in values.items() if group == g and (size is None or n == size)]
    assert len(part) == (72 if size is None else 24)
    return {k: sum(row[k] for row in part)/len(part) for k in NAMES}


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    raw = {t: replay(t) for t in (1, 2, 0)}
    assert len({v[0] for v in raw.values()}) == 1
    cases = {(t, g): portion(raw[t][1], g) for g in GROUPS for t in raw}
    ranking = sorted(NAMES, key=cases[1, GROUPS[0]].get)
    pick = ranking[0]
    t1, t2 = [cases[t, "transfer"] for t in (1, 2)]
    passed = all(r[pick] <= min(r.values())*1.10 for r in (t1, t2))
    lines = [
        "# Comparing 24 exact calculations in Go", "",
        "[Plan](PLAN.md) · [Build and check](README.md) · [Timings](measurements) · [Rebuild](audit.py)", "",
        f"Method [{pick}](solvers/solve_{pick}.go) led on the first 72 initial problems and "
        f"{'met' if passed else 'missed'} the transfer target. Its mean time across the 72 transfer jobs was "
        f"{t1[pick]:,.2f} and {t2[pick]:,.2f} nanoseconds. The median candidate took "
        f"{median(t1.values())/t1[pick]:.3f}× and {median(t2.values())/t2[pick]:.3f}× as long. "
        "This comparison begins with validated numbers in a running Go program and ends with an exact integer. "
        "Parsing, starting a process and printing the answer cost extra.", "",
        "## All candidates", "",
        "Each time column gives the mean of the job medians in nanoseconds. The first time column alone determined "
        "the selection. Each allocation column gives mean allocations per call in that set, measured separately "
        "after one warm-up. The measurement counts heap allocations without measuring their size.", "",
        "| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Allocations initial | Allocations transfer |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in ranking:
        cells = [f"{cases[t,g][k]:,.2f}" for g in GROUPS for t in (1, 2)]
        cells.extend(f"{cases[0,g][k]:,.2f}" for g in GROUPS)
        lines.append(f"| [{k}](solvers/solve_{k}.go) | " + " | ".join(cells) + " |")
    lines.extend(["", "## The selected method by length", "",
        "The fastest candidate for a particular subset is shown for context. The fixed selection is used in every row. "
        "The rank counts methods with a strictly smaller total and adds one. Overhead is relative to the fastest method "
        "on that row.", "",
        "| Pass | Inputs | Positions | Selected ns | Rank | Fastest | Fastest ns | Overhead |",
        "| ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |"])
    for t in (1, 2):
        for g in GROUPS:
            for size in (None, *SIZES):
                label = {None: "All", 8: "8", 200000: "200,000", 10**15: "10¹⁵"}[size]
                row = portion(raw[t][1], g, size)
                best = min(row, key=row.get)
                rank = 1+sum(v < row[pick] for v in row.values())
                lines.append(f"| {t} | {g} | {label} | {row[pick]:,.2f} | {rank} | {best} | "
                             f"{row[best]:,.2f} | {100*(row[pick]/row[best]-1):.2f}% |")
    lines.extend(["", f"Each of {len(NAMES)*144*BLOCKS*2:,} timing observations returned the exact expected integer. "
                  "The second pass reversed job and method order. Both ran on one Apple Silicon Mac with one Go "
                  "scheduler processor. Application inputs were already known from the Python study. "
                  "These rankings do not predict other workloads.", "",
                  f"All three recordings used the same executable with SHA-256 `{raw[1][0]}`."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("verify", "report"))
    if p.parse_args().mode == "report":
        print(report(), end="")
    else:
        assert report().encode("utf-8") == (HERE / "RESULTS.md").read_bytes()
        print("Verified all native rounded measurements")
