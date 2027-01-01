"""Rebuild and check first-call comparisons from the recorded grid jobs."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from time_call import replay, MODES, SIZES, NAMES


def stats(rows, mode, size, key):
    jobs = [rows[mode,k,size] for k in NAMES]
    x,y = ([r[name] for r in jobs] for name in (key,"grid"))
    r = [a/b for a,b in zip(x,y)]
    w = sum(x>1 for x in r)
    t = sum(x==1 for x in r)
    divisor = 1000 if mode == "call" else 10**6
    return mean(x)/divisor,mean(y)/divisor,sum(x)/sum(y),w,t,len(r)-w-t,min(r),max(r)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    v1,h1,first = replay(1)
    v2,h2,second = replay(2)
    passes = (first,second)
    for k in ("grid/speedups/grid.py","grid/speedups/_grid.py","grid/speedups/_quartic.py",
              "grid/speedups/rounded.py","grid/speedups/__init__.py"):
        assert h1[k] == h2[k]
    def ratios(size,key,boundaries):
        return [stats(rows,mode,size,key)[2] for mode in boundaries for rows in passes]
    a,b = ratios(SIZES[1],"loop",["call"])
    c,d = ratios(SIZES[1],"columns",["call"])
    assert min(a,b) >= 10 and min(c,d) >= 2
    lines = [
        "# What does the first checked grid total cost?", "",
        "[Protocol](PLAN.md) · [Arithmetic comparison](../RESULTS.md) · "
        "[Measurements](measurements) · [Timing code](time_call.py)", "",
        "On 24 additional grids of 640 × 480, ordinary application loops took "
        f"{a:,.1f}× and {b:,.1f}× as long as the checked function with the interpreter running. "
        f"Summing one whole column at a time took {c:.2f}× and {d:.2f}× as long. Both comparisons "
        "cleared the requirements for integration.", "",
        "## From process launch", "",
        "Each ratio compares totals of the 24 per-application medians. A ratio above one favors "
        "the grid function. A recommendation requires at least 1.10× in all four launch comparisons.", "",
        "| Dimensions | Control | Empty first | Empty second | Prepared first | Prepared second | Meets launch rule |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |"]
    def controls(size):
        return ["columns"] if size == SIZES[-1] else ["loop","columns"]
    for w,h in SIZES:
        for key in controls((w,h)):
            results = ratios((w,h),key,["empty","prepared"])
            line = " | ".join(f"{r:.3f}×" for r in results)
            flag = "Yes" if min(results) >= 1.10 else "No"
            lines.append(f"| {w:,} × {h:,} | {key} | {line} | {flag} |")
    lines += [
        "", "## Individual results", "",
        f"Pass one used CPython {v1} on an Apple Silicon Mac. Pass two used {v2} on that machine "
        "with job and method orders reversed. The times are means of 24 medians. For each problem "
        "we ran seven blocks for calls and three for each launch setting. Low and high give the range "
        "of individual ratios. The win counts belong to the checked function.", "",
        "| Pass | Boundary | Grid | Control | Control time | Checked time | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for turn,rows in enumerate(passes,1):
        for mode in MODES:
            units = "µs" if mode == "call" else "ms"
            for w,h in SIZES:
                for key in controls((w,h)):
                    x,y,r,won,tied,lost,lo,hi = stats(rows,mode,(w,h),key)
                    lines.append(f"| {turn} | {mode} {units} | {w:,} × {h:,} | {key} | {x:,.3f} | {y:,.3f} "
                                 f"| {r:.3f}× | {won} / {tied} / {lost} | {lo:.3f}× | {hi:.3f}× |")
    lines += [
        "", "## Timing boundaries", "",
        "The 2,688 in-memory calls include all of the public function's checks. The 2,304 launches "
        "include starting an interpreter, importing the required code, reading the same JSON, decoding "
        "it and printing the exact answer through process exit. The grid function converts the lists "
        "into tuples before checking every input. Both controls operate on lists and perform no extra "
        "validation. All answers matched a separate calculation based on rational crossings and "
        "fourth-degree interpolation.", "",
        "The loop tests each point in a rectangle. The column control uses the active constraints "
        "to sum all valid points in a column with arithmetic. At 100,000 × 120,000 only that stronger "
        "control was timed. The [arithmetic study](../RESULTS.md) covers dedicated shortcuts for "
        "each application.", "",
        "Bytecode writes were disabled during the measurements. The empty setting started with an empty "
        "bytecode directory. The prepared setting created bytecode before timing. Neither clears the file "
        "cache of the operating system. Installation and generating the input are outside both clocks.", "",
        "## Reproduce the comparison", "",
        "Run from this directory. Verification uses the stored times. Send new measurements to fresh paths.", "",
        "~~~sh", "python3 -IBS -bb check.py", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
        'python3.13 -IBS -bb time_call.py --turn 1 --dest "$work/one.jsonl"',
        'python3.15 -IBS -bb time_call.py --turn 2 --dest "$work/two.jsonl"', "~~~"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("report","verify"))
    args = ap.parse_args()
    page = report()
    if args.action == "report":
        print(page,end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes() == page.encode("utf-8")
        print("Verified 2,688 grid calls and 2,304 full launches")
