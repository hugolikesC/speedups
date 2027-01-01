"""Reconstruct each comparison using the input, exact answer and method order."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import replay, SIZES, FAMILIES, NAMES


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
    assert tuple(names[:-2]) == NAMES and calls+calls2 == 51744
    ranking = rank(a, names[:-2])
    best = ranking[0]
    passes = (a, b)
    ratios = [stats(data, "transfer", 200000, best, "loop")[2] for data in passes]
    wins = [stats(data, "transfer", 8, best, "loop")[3] for data in passes]
    custom = [stats(data, "transfer", 200000, best, "specialist")[3] for data in passes]
    assert min(ratios) >= 10
    lines = [
        "# Pricing a rounded quantity when both time and volume matter", "",
        "[Plan and limits](PLAN.md) · [Methods](solvers) · [Independent check](reference.py) · "
        "[Measurements](measurements) · [Directed tests](probes)", "",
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
        "The [initial applications](applications) and [transfer applications](transfer) each have a local "
        "loop implementing their charging rules directly. The second group uses decreasing lines and signed "
        "offsets. [Initial specialists](specialists) and [transfer specialists](experts) know their own "
        "application structures. They can call the same cubic arithmetic routine. No direct loop was timed "
        "for a quadrillion positions. We report observed times only.", "",
        "Each time is the mean of 24 per-application medians in microseconds, across seven blocks. A ratio "
        "above one favors the selected method over the named control. Low and high show per-job ratios.", "",
        "| Pass | Group | Length | Control | Control µs | Selected µs | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for turn, rows in enumerate(passes, 1):
        for group in FAMILIES:
            for n in SIZES:
                for ref in (("loop", "specialist") if n < SIZES[-1] else ("specialist",)):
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
        lines.append(f"| [{k}](solvers/{k}/solver.py) | {score/1000:.3f} | {cells} |")
    lines += ["", "## Correctness and replay", "",
              "Each of the 24 general methods passed all 3,072 checks. They cover 432 generated application "
              "examples, 144 [known results](cases), 2,304 randomized inputs, 48 boundary examples and "
              "144 directed probes. The reference searches each monotone part of a quadratic, uses interpolation "
              "to recover the active polynomial, then uses a separate sum over horizontal strips. Small cases "
              "also have a direct evaluator. All 51,744 timed results matched the expected integers. "
              "These are finite checks of this bounded input language.", "",
              "Run the following from this directory with the repository present. Verification loads stored "
              "times. Collect fresh trials in a separate directory.", "",
              "```sh","python3 -IBS -bb control.py","python3 -IBS -bb audit.py verify",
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
        print("Verified all 51,744 timed results")
