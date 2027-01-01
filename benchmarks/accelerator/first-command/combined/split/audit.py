"""Audit the field decoder selection and per-packet timings."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from trials import replay, GROUPS, BLOCKS, NAMES


def stats(data, name, group):
    rows = [r for (g, _), r in data.items() if g == group]
    assert len(rows) == 24
    a, b = (sum(r[k] for r in rows)/len(rows) for k in ("Standard", name))
    wins = sum(r[name] < r["Standard"] for r in rows)
    ties = sum(r[name] == r["Standard"] for r in rows)
    return a/1000, b/1000, a/b, wins, ties, len(rows)-wins-ties


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    trials = [replay(t) for t in (1, 2)]
    assert trials[0][:2] == trials[1][:2] and not trials[0][1]
    passes = [item[2] for item in trials]
    order = sorted(NAMES, key=lambda k: stats(passes[0], k, "initial")[1])
    pick = order[0]
    normal = [stats(p, pick, "transfer")[2] for p in passes]
    escaped = [stats(p, pick, "escaped")[2] for p in passes]
    met = min(normal) >= 1.30 and min(escaped) >= 1/1.10
    lines = [
        "# Reading three fields from a mixed request", "",
        "[Plan](PLAN.md) · [Implementation](solvers) · [Recordings](measurements) · [Verification](audit.py)", "",
        f"Method [{pick}](solvers/split_{pick}.go) led on the development pass and "
        f"{'met' if met else 'missed'} the adoption rule. On the compact transfer inputs the standard reader took "
        f"{normal[0]:.3f}× and {normal[1]:.3f}× as long. On escaped commands, which take the general path, "
        f"those ratios were {escaped[0]:.3f}× and {escaped[1]:.3f}×.", "",
        "Each job is 32 prepared lines in memory. The complete reader checks all outer fields and validates the JSON "
        "data. It does not solve the request. The clock excludes input generation, file I/O, starting the process, "
        "arithmetic and output. Times are the mean of 24 job medians in microseconds. A ratio above one favors the "
        "selected method. The two passes ran on one Apple Silicon Mac with one Go scheduler processor. "
        "Pass two reversed job and method order.", "",
        "| Pass | Cases | Standard µs | Selected µs | Ratio | Wins | Ties | Losses |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for t, data in enumerate(passes, 1):
        for g in GROUPS:
            a, b, r, w, ties, losses = stats(data, pick, g)
            lines.append(f"| {t} | {g} | {a:.3f} | {b:.3f} | {r:.3f}× | {w} | {ties} | {losses} |")
    lines.extend(["", "## All ratios to the standard reader", "",
        "| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Escaped 1 | Escaped 2 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for k in order:
        values = [stats(data, k, group)[2] for group in GROUPS for data in passes]
        cells = " | ".join(f"{r:.3f}×" for r in values)
        lines.append(f"| [{k}](solvers/split_{k}.go) | {cells} |")
    lines.extend(["", f"All 24 partial readers agreed on 10,176 input lines before measurement. "
                  f"The controller checked every field of {25*2*72*BLOCKS*32:,} decoded requests in "
                  f"{25*2*72*BLOCKS:,} timed packets. The transfer inputs use new parameter values in the "
                  "same applications as development.", "", "## Reproduction", "",
                  "Use a trusted checkout with Python 3.10 or later and a local Go toolchain. The published passes used Go 1.27.5. "
                  "Python 3.13 and 3.15 controlled passes one and two respectively.", "",
                  "```sh", "work=$(mktemp -d)", 'python3 -IBS -bb trials.py build "$work/bench"',
                  'python3 -IBS -bb trials.py check "$work/bench"', "python3 -IBS -bb audit.py verify",
                  'python3 -IBS -bb trials.py record "$work/bench" --turn 1 --dest "$work/fresh-1.jsonl"',
                  'python3 -IBS -bb trials.py record "$work/bench" --turn 2 --dest "$work/fresh-2.jsonl"',
                  "```", "", f"Test binary SHA-256 `{trials[0][0]}`."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("report", "verify"))
    if p.parse_args().mode == "report":
        print(report(), end="")
    else:
        assert report().encode("utf-8") == (HERE / "RESULTS.md").read_bytes()
        print("Verified all outer reader timings")
