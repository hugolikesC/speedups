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
    assert tuple(names) == LABELS and calls+calls2 == 55104
    ranking = rank(a,names[:-3])
    best = ranking[0]
    passes = (a,b)
    def ratio(control):
        return [stats(table,"transfer",SIZES[1],best,control)[2] for table in passes]
    loops = ratio("loop")
    cols = ratio("columns")
    first = ratio("Original")
    wins = [stats(table,"transfer",SIZES[0],best,"loop")[3] for table in passes]
    custom = [stats(table,"transfer",SIZES[1],best,"specialist")[3] for table in passes]
    assert min(loops) >= 10 and min(cols) >= 2
    lines = [
        "# Sum a clipped grid by following the edges", "",
        "[Plan and derivation](PLAN.md) · [Methods](solvers) · [Reference calculations](control.py) · "
        "[Applications](applications) · [Additional applications](transfer) · [Measurements](measurements)", "",
        f"[{best}](solvers/{best}/solver.py) had the lowest sum of 72 first-pass medians on the initial "
        "applications. On 24 additional grids of 640 × 480, ordinary loops took "
        f"{loops[0]:,.1f}× and {loops[1]:,.1f}× as long. Computing one column at a time took "
        f"{cols[0]:,.2f}× and {cols[1]:,.2f}× as long. The general winner beat an application specialist "
        f"on {custom[0]} and {custom[1]} of those 24 grids. On a 3 × 4 grid it beat an ordinary loop "
        f"on {wins[0]} and {wins[1]} of the 24 applications.", "",
        f"Each timing covers one calculation on already valid input. CPython {v1} ran first on an "
        f"Apple Silicon Mac. CPython {v2} ran second on the same machine with job and method orders "
        "reversed. No plan or answer was shared between inputs. Imports, generation, validation "
        "and answer checking are outside the clock.", "",
        "## What each control does", "",
        "The loops evaluate each application's conditions and charge directly. The column method uses "
        "finite sums of powers to replace the inner loop. The original method finds every pair of edge "
        "crossings before choosing active limits. The [initial specialists](specialists) and "
        "[additional specialists](experts) can use features of a single application. Both groups of "
        "specialists have access to cubic and fourth-degree arithmetic.", "",
        "Every additional application has a mixed constraint whose slope in lowest terms has a denominator "
        "over one million. A particular constraint can be redundant. The biggest grids have 10¹⁵ columns "
        "and 10¹⁵ − 37 rows. At that size we timed only methods that avoid scanning rows or columns.", "",
        f"The original method took {first[0]:.2f}× and {first[1]:.2f}× as long as the winner on the 640 × 480 "
        "additional grids. The table gives the mean of 24 medians in microseconds, each based on seven "
        "blocks. Ratios above one favor the selected method. The low and high columns show individual ratios.", "",
        "| Pass | Group | Grid | Control | Control µs | Selected µs | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for turn, rows in enumerate(passes, 1):
        for group in FAMILIES:
            for n in SIZES:
                for ref in (("loop", "columns", "Original", "specialist") if n < SIZES[-1] else ("Original", "specialist")):
                    x,y,r,w,t,l,low,high = stats(rows,group,n,best,ref)
                    lines.append(f"| {turn} | {group} | {'large' if n == SIZES[2] else f'{n[0]} × {n[1]}'} | {ref} | {x:,.3f} | {y:,.3f} | {r:,.3f}× | "
                                 f"{w} / {t} / {l} | {low:,.3f}× | {high:,.3f}× |")
    lines += ["", "## Selection order", "",
              "The selection column sums all 72 development medians in microseconds. The remaining columns "
              "show mean microseconds for the 24 transfer jobs at each grid size in each pass.", "",
              "| Method | Selection sum | 3 × 4 first | 640 × 480 first | Large first | 3 × 4 second | 640 × 480 second | Large second |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in ranking:
        score = sum(sum(times(a,"applications",n,k)) for n in SIZES)
        cells = " | ".join(f"{mean(times(rows,'transfer',n,k))/1000:.3f}" for rows in passes for n in SIZES)
        link = "control.py" if k == "Original" else f"solvers/{k}/solver.py"
        lines.append(f"| [{k}]({link}) | {score/1000:.3f} | {cells} |")
    lines += ["", "## Correctness and replay", "",
              "The 24 alternatives and the original method were checked on 2,452 grid totals. The checks "
              "included 576 application examples, 1,600 generated small grids, 180 larger grids and 96 "
              "[closed-form tests](cases). All 55,104 timed calculations matched the expected integer. "
              "For large grids, we independently interpolated the edge sums and also checked the "
              "transposed grid with x and y exchanged. These are finite tests of a bounded family.", "",
              "Run the following from this directory with the repository present. Verification loads stored "
              "times. Collect fresh trials in a separate directory.", "",
              "```sh","python3 -IBS -bb model.py","python3 -IBS -bb validate.py",
              "python3 -IBS -bb audit.py verify",
              'work=$(mktemp -d)', 'python3.13 -IBS -bb measure.py --turn 1 --dest "$work/one.jsonl"',
              'python3.15 -IBS -bb measure.py --turn 2 --dest "$work/two.jsonl"',"```"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("report", "verify"))
    action = ap.parse_args().mode
    page = report()
    if action == "report":
        print(page, end="")
    else:
        assert page.encode("utf-8") == (HERE/"RESULTS.md").read_bytes()
        print("Verified all 55,104 timed results")
