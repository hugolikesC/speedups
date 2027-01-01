"""Check all recorded schedules and reconstruct the fourth-degree ranking."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from trials import replay, SHAPES, GROUPS


def column(table, method, group="transfer", shape=None):
    return [row[method] for (part, kind, _),row in table.items()
            if part == group and shape in (None, kind)]


def rank(rows, names):
    return sorted(names,key=lambda k:sum(column(rows,k,"initial")))


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    v1,c1,f1,n1,one = replay(1)
    v2,c2,f2,n2,two = replay(2)
    assert n1 == n2 and len(n1) == 25 and not f1 and not f2 and c1 == c2 and sum(c1.values()) == 1443
    ranking = rank(one,n1)
    pick = ranking[0]
    assert pick == "BW"
    passes = one,two
    a,b = (mean(column(rows,"Reference"))/mean(column(rows,pick)) for rows in passes)
    first,second = (mean(column(rows,pick))/1000 for rows in passes)
    lines = [
        "# An extra degree for a charge over a rounded line", "",
        "[Problem and ranking rule](PLAN.md) · [Source](solvers) · [Independent reference](oracle.py) · "
        "[Raw measurements](measurements)", "",
        f"[{pick}](solvers/{pick}/solver.py) had the lowest sum of the 96 initial medians in the first pass. "
        f"On the other 96 inputs it averaged {first:.2f} and {second:.2f} microseconds. The independent "
        f"interpolation reference took {a:.2f}× and {b:.2f}× as long. This is a comparison with a checker. "
        "The next-best arithmetic methods were close, and [R](solvers/R/solver.py) had a slightly lower "
        "average on the transfer set in both passes.", "",
        "The selected method carries a cubic first difference in the rounded quantity. Taking a difference "
        "reduces degree by one. Summing that difference over the positions in a missing strip raises the "
        "degree by one again. Swapping axes turns the correction into another floor sum with a smaller "
        "denominator. A common integer scale of 12 keeps all the intermediate steps exact. The formula "
        "also handles negative shifts, decreasing schedules and empty ranges.", "",
        f"The two passes used CPython {v1} and {v2} on one Apple Silicon Mac. They reverse orders and "
        "use seven blocks per job. Importing, checking the answer and preparing coefficients are outside "
        "the clock. A paired comparison of full applications has a different timing boundary.", "",
        "## Transfer by shape", "",
        "Each group averages 16 per-job medians in microseconds. Ratios above one favor BW.", "",
        "| Pass | Shape | Reference | BW | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for t,rows in enumerate(passes,1):
        for kind in SHAPES:
            base,new = (column(rows,key,"transfer",kind) for key in ("Reference",pick))
            assert len(base) == len(new) == 16
            wins = sum(x > y for x,y in zip(base,new))
            ties = sum(x == y for x,y in zip(base,new))
            ratios = [x/y for x,y in zip(base,new)]
            lines.append(f"| {t} | {kind} | {mean(base)/1000:.3f} | {mean(new)/1000:.3f} | "
                         f"{sum(base)/sum(new):.3f}× | {wins} / {ties} / {16-wins-ties} | "
                         f"{min(ratios):.3f}× | {max(ratios):.3f}× |")
    lines += ["","## Full ranking", "",
              "The columns average per-job medians in microseconds. The winner was fixed by the first column of times.", "",
              "| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for key in ranking:
        target = "oracle.py" if key == "Reference" else f"solvers/{key}/solver.py"
        values = " | ".join(f"{mean(column(table,key,group))/1000:.3f}" for group in GROUPS for table in passes)
        lines.append(f"| [{key}]({target}) | {values} |")
    lines += ["", "## What we verified", "",
              "Each candidate matched 75 single-term results, 540 small schedules, 96 periodic totals, "
              "72 endpoints of large consecutive lengths and 660 [paired-floor controls](../control.py). "
              "All 67,200 timed calls agreed with their expected integer. Passing a finite test set does "
              "not prove equivalence for all possible inputs.", "", "## Run the comparison", "",
              "Use a trusted repository checkout and Python 3.10 or newer. Run the following in this directory. "
              "The replay checks input fingerprints, reconstructed reference answers and timing dimensions. "
              "Use two separate paths for new measurements.", "",
              "```sh", "python3 -IBS -bb trials.py screen","python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
              'python3.13 -IBS -bb trials.py record --turn 1 --dest "$work/one.jsonl"',
              'python3.15 -IBS -bb trials.py record --turn 2 --dest "$work/two.jsonl"',"```"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=("report","verify"))
    args = ap.parse_args()
    page = report()
    if args.mode == "report":
        print(page,end="")
    else:
        assert page.encode("utf-8") == (HERE/"RESULTS.md").read_bytes()
        print("Verified 67,200 timed fourth-degree calculations")
