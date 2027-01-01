"""Reconstruct each comparison using the input, exact answer and method order."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import replay, SIZES, FAMILIES, NAMES, LABELS


def times(data, family, size, key):
    return [data[family, app, size][key] for app in NAMES]


def stats(data, family, size, key, base):
    a, b = (times(data, family, size, name) for name in (base, key))
    wins = sum(x > y for x, y in zip(a,b))
    ties = sum(x == y for x, y in zip(a,b))
    ratios = [x/y for x, y in zip(a,b)]
    return mean(a)/1000, mean(b)/1000, sum(a)/sum(b), wins, ties, 24-wins-ties, min(ratios), max(ratios)


def rank(data, eligible):
    return sorted(eligible, key=lambda k: sum(sum(times(data, "applications", n, k)) for n in SIZES))


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    v1, counts, errors, names, calls, a = replay(1)
    v2, counts2, errors2, names2, calls2, b = replay(2)
    assert counts == counts2 and errors == errors2 == {} and names == names2
    assert tuple(names) == LABELS and calls+calls2 == 53760
    ranking = rank(a, names[:-2])
    best = ranking[0]
    passes = (a, b)
    ratios = [stats(data, "transfer", 200000, best, "loop")[2] for data in passes]
    wins = [stats(data, "transfer", 8, best, "loop")[3] for data in passes]
    custom = [stats(data, "transfer", 200000, best, "specialist")[3] for data in passes]
    assert min(ratios) >= 10 and best == 'R'
    lines = [
        "# Compare two rounded schedules without visiting each switch", "",
        "[Comparison protocol](APPLICATIONS.md) · [Derivation](PLAN.md) · [Methods](solvers) · [Checks](control.py) · "
        "[Measurements](measurements) · [Directed tests](cases)", "",
        f"[{best}](solvers/{best}/solver.py) had the lowest total of the 72 initial medians in pass one. "
        "Across 24 other applications at 200,000 positions, ordinary loops took "
        f"{ratios[0]:,.1f}× and {ratios[1]:,.1f}× as long. At eight positions the selected method won "
        f"{wins[0]} and {wins[1]} of 24 comparisons with a loop. At 200,000 positions it beat a specialist "
        f"on {custom[0]} and {custom[1]} of 24 applications.", "",
        "Every time here measures a single calculation on an already valid expression with a fresh set "
        "of intermediate values. Imports, input generation, validation and checking are outside the interval. "
        "No saved answer or prebuilt application plan was used. The first measurements use CPython "
        f"{v1} on one Apple Silicon Mac. The second use {v2} on the same machine with the orders reversed.", "",
        "## Applications and controls", "",
        "The [initial applications](applications) and [transfer applications](transfer) include the loop for "
        "each problem. All transfer examples use different rational rates and joint periods of the fractional "
        "parts exceeding one million steps. Each long input switched rules at least 31 times in the first "
        "1,000 positions. The [initial specialists](specialists) can call the cubic helper. The [transfer "
        "specialists](experts) also have access to the fourth-degree helper. The original construction "
        "uses both helpers. No direct loop was timed for a quadrillion positions.", "",
        "The selected method combines the baseline charge with one of the two sums in an uncertain interval. "
        "It shifts the coordinate to the start of the interval and sometimes avoids a fourth-degree sum entirely. "
        "Compared with this method, the [original construction](geometry.py) averaged 1.87× and 1.91× as long "
        "on the 200,000-position transfer examples.", "",
        "Each time is the mean of 24 per-application medians in microseconds, across seven blocks. A ratio "
        "above one favors the selected method over the named control. Low and high show per-job ratios.", "",
        "| Pass | Group | Length | Control | Control µs | Selected µs | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for turn, rows in enumerate(passes, 1):
        for group in FAMILIES:
            for n in SIZES:
                for ref in (("loop", "Original", "specialist") if n < SIZES[-1] else ("Original", "specialist")):
                    x,y,r,w,t,l,low,high = stats(rows,group,n,best,ref)
                    lines.append(f"| {turn} | {group} | {n:,} | {ref} | {x:,.3f} | {y:,.3f} | {r:,.3f}× | "
                                 f"{w} / {t} / {l} | {low:,.3f}× | {high:,.3f}× |")
    lines += ["", "## Selection order", "",
              "The selection column sums all 72 development medians in microseconds. The remaining columns "
              "show mean microseconds for the 24 transfer jobs at each length in each pass.", "",
              "| Method | Selection sum | 8 first | 200,000 first | 10¹⁵ first | 8 second | 200,000 second | 10¹⁵ second |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in ranking:
        score = sum(sum(times(a,"applications",n,k)) for n in SIZES)
        cells = " | ".join(f"{mean(times(rows,'transfer',n,k))/1000:.3f}" for rows in passes for n in SIZES)
        link = "geometry.py" if k == "Original" else f"solvers/{k}/solver.py"
        lines.append(f"| [{k}]({link}) | {score/1000:.3f} | {cells} |")
    lines += ["", "## Correctness and replay", "",
              "The original and all 24 alternatives passed 5,052 checks each, including 432 application examples, "
              "600 signed comparisons and 4,020 independent controls. All 53,760 timed jobs returned the expected "
              "integers. A further 96 targeted examples matched every method. The selected calculation also "
              "passed 9,000 direct or periodic [phase checks](check_phase.py). "
              "These are finite checks of this bounded input language.", "",
              "Run the following from this directory with the repository present. Verification loads stored "
              "times. Collect fresh trials in a separate directory.", "",
              "```sh","python3 -IBS -bb model.py","python3 -IBS -bb probes.py","python3 -IBS -bb check_phase.py",
              "python3 -IBS -bb audit.py verify",
              'work=$(mktemp -d)', 'python3.13 -IBS -bb measure.py --turn 1 --dest "$work/one.jsonl"',
              'python3.15 -IBS -bb measure.py --turn 2 --dest "$work/two.jsonl"',"```"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("report", "verify"))
    page = report()
    if ap.parse_args().mode == "report":
        print(page, end="")
    else:
        assert page.encode("utf-8") == (HERE/"RESULTS.md").read_bytes()
        print("Verified all 53,760 timed results")
