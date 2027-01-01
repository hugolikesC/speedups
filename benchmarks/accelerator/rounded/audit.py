"""Rebuild the first-call comparison from recorded times and exact inputs."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import BLOCKS, GROUPS, NAMES, SIZES, replay

LABELS = ("8", "200,000", "10¹⁵")


def total(rows, name):
    return sum(record[name] for _, record in rows)


def compare(rows, base, choice):
    ratios = [row[base]/row[choice] for _, row in rows]
    wins = sum(r > 1 for r in ratios)
    ties = sum(r == 1 for r in ratios)
    left, right = (total(rows, key) / len(rows) for key in (base, choice))
    return left, right, left/right, wins, ties, len(rows)-wins-ties, min(ratios), max(ratios)


def subset(rows, size):
    part = [row for row in rows if row[0][1] == size]
    assert len(part) == len(NAMES)
    return part


def ratio(r):
    return f"{r:,.3f}×"


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    data = {(group, turn): replay(turn, group) for group in GROUPS for turn in (1, 2)}
    initial = data["applications", 1]
    ranking = sorted(NAMES, key=lambda k: total(initial, k))
    choice = ranking[0]
    passes = [compare(subset(data["transfer", t], 200000), "Loop", choice) for t in (1, 2)]
    met = all(v[2] >= 20 and v[3] >= 22 for v in passes)
    calls = sum(len(row) for rows in data.values() for _, row in rows) * BLOCKS
    assert calls == (24*72*4 + 48*4 + 72*2) * BLOCKS
    small = [compare(subset(data["transfer", t], 8), "Loop", choice) for t in (1, 2)]
    experts = [compare(subset(data["transfer", t], 200000), "Tailored", choice) for t in (1, 2)]

    lines = [
        "# The cost of rounding in a first calculation", "",
        "[Decision rule](PLAN.md) · [Method](README.md) · [Observations](measurements) · [Rebuild](audit.py)", "",
        f"Method [{choice}](methods/{choice}/README.md) had the lowest total on the first 72 initial jobs. "
        f"It {'met' if met else 'missed'} the transfer target. With 200,000 positions, the 24 application loops took "
        f"{ratio(passes[0][2])} and {ratio(passes[1][2])} as long overall. The method won "
        f"{passes[0][3]} and {passes[1][3]} of those 24 comparisons. At eight positions it won "
        f"{small[0][3]} and {small[1][3]}. Against the tailored implementations at 200,000 positions it won "
        f"{experts[0][3]} and {experts[1][3]}.", "",
        "All observations use an already running Python process and already prepared arguments. "
        "Each clock covers one method call and its return. Input checks, query parsing, interpreter startup and "
        "checking the returned integer are separate. Times are means of job medians over nine blocks. "
        "Ratios divide the sum of control medians by the sum for the selected method. A value above one favors that method. "
        "The two passes used Python 3.13 and 3.15 on one Apple Silicon Mac.", "",
        "## Performance by length", "",
        "| Pass | Inputs | Positions | Control | Control µs | Selected µs | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for t in (1, 2):
        for group in GROUPS:
            for size, label in zip(SIZES, LABELS):
                rows = subset(data[group, t], size)
                for control in ("Loop", "Tailored"):
                    if control not in rows[0][1]:
                        continue
                    a, b, r, w, ties, losses, lo, hi = compare(rows, control, choice)
                    lines.append(f"| {t} | {group} | {label} | {control} | {a/1000:,.3f} | {b/1000:,.3f} | "
                                 f"{ratio(r)} | {w} | {ties} | {losses} | {ratio(lo)} | {ratio(hi)} |")

    lines.extend(["", "## The 24 general methods", "",
                  "Mean microseconds per job across all three lengths. The first time column alone determined the choice. "
                  "The methods are listed in order of that column. Each method receives the same ten coefficients, "
                  "even when only a few terms matter.", "",
                  "| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 |",
                  "| --- | ---: | ---: | ---: | ---: |"])
    for k in ranking:
        cells = " | ".join(f"{total(rows, k)/len(rows)/1000:.3f}" for rows in data.values())
        lines.append(f"| [{k}](methods/{k}/candidate.py) | {cells} |")

    for t in (1, 2):
        lines.extend(["", f"## Individual transfer ratios on pass {t}", "",
                      "The first two columns compare with each application's loop. The final three compare with "
                      "the corresponding tailored solver. No loop was run at 10¹⁵.", "",
                      "| Application | Loop 8 | Loop 200,000 | Tailored 8 | Tailored 200,000 | Tailored 10¹⁵ |",
                      "| --- | ---: | ---: | ---: | ---: | ---: |"])
        for k in NAMES:
            rows = {n: rec for (key, n, _), rec in data["transfer", t] if key == k}
            ratios = [ratio(rows[n][b]/rows[n][choice]) for b in ("Loop", "Tailored") for n in SIZES if b in rows[n]]
            assert len(ratios) == 5
            lines.append(f"| [{k}](transfer/{k}/workload.py) · [solver](specialists/{k}/specialist.py) | "
                         + " | ".join(ratios) + " |")

    lines.extend(["", f"The timers captured {calls:,} calls with exact integer checks, including "
                  f"{24*72*4*BLOCKS:,} general solutions, {48*4*BLOCKS:,} loop calls and "
                  f"{72*2*BLOCKS:,} tailored solutions. The recorded files contain nanoseconds for each call, "
                  "a reproducible schedule, input identifiers and fingerprints of the arguments and expected answer."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("report", "verify"))
    if p.parse_args().mode == "report":
        print(report(), end="")
    else:
        assert report().encode("utf-8") == (HERE / "RESULTS.md").read_bytes()
        print("Verified the selection, inputs, calls, comparisons and recorded tables")
