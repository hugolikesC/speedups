"""Rebuild the first function-level loop comparison from the observations."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from time_call import replay, SIZES, MODES


def values(table,mode,size,method="first"):
    rows=[v for (m,k,s),v in table.items() if mode==m and size==s]
    assert len(rows)==24
    orig=[v["original"] for v in rows]
    used=[v[method] for v in rows]
    ratio=sum(orig)/sum(used)
    wins=sum(a>b for a,b in zip(orig,used))
    ties=sum(a==b for a,b in zip(orig,used))
    return ratio,mean(orig)/1e6,mean(used)/1e6,wins,ties,min(a/b for a,b in zip(orig,used)),sum(v["route"]!="original" for v in rows)


def report():
    h1,t1=replay(1)
    h2,t2=replay(2)
    assert h1["sources"]==h2["sources"]
    tables=(t1,t2)
    times=[values(t,"call","large")[0] for t in tables]
    ratios=[values(t,m,"large")[0] for m in MODES[1:] for t in tables]
    lines=["# The first call on an existing Python loop", "",
        "[Plan](PLAN.md) · [Initial wrapper](initial/loops.py) · [Analysis](initial/_loop_plan.py) · "
        "[Tests](check.py) · [Measurements](measurements) · [Timing driver](time_call.py)", "",
        f"The initial wrapper chose shortcuts for 23 of 24 independent functions at the two larger sizes. "
        f"In a running interpreter the ordinary functions took {times[0]:.2f}× and {times[1]:.2f}× "
        f"as long on the large mix, including the time to analyse each function. Starting a new process "
        f"for each request changed those ratios to {min(ratios):.2f}× through {max(ratios):.2f}×.", "",
        "Every result includes [the descending loop](transfer/AY/workload.py) that used the original "
        "function. Rewriting its iteration from the high end produced a constant above the coefficient "
        "limit. Small jobs also used the plain functions after the wrapper inspected them. "
        "This preserves the calculation while adding overhead.", "",
        "## Launch through exit", "",
        "Each ratio is the ordinary time divided by the accelerated time, using sums of per-job medians. "
        "A recommendation for a size requires 1.10× in all four comparisons.","",
        "| Size | Empty first | Empty second | Prepared first | Prepared second | Meets rule |",
        "| --- | ---: | ---: | ---: | ---: | --- |"]
    for size in SIZES:
        scores=[values(t,m,size)[0] for m in MODES[1:] for t in tables]
        bound="Yes" if min(scores)>=1.10 else "No"
        lines.append("| "+size+" | "+" | ".join(f"{x:.3f}×" for x in scores)+" | "+bound+" |")
    lines += ["", "## Full results", "",
        "The small mix uses eight iterations or a 3 × 4 grid. Medium uses 200,000 or a 640 × 480 grid. "
        "Large uses one million or 1,600 × 1,200. Each includes six functions per shape. "
        "The in-memory first call includes reading the source and creating a wrapper, with library "
        "modules already available in the interpreter. Wrapped calls reuse that analysis. Neither reuses answers.",
        "", "Times are the mean of 24 per-job medians, each over three trials. Individual wins, ties and "
        "losses compare those medians. A ratio below one means a slowdown. The worst ratio is the lowest "
        "across the 24 functions. No job is dropped.","",
        "| Pass | Setting | Size | Method | Plain ms | Method ms | Ratio | Wins / ties / losses | Worst | Shortcuts |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,t in enumerate(tables,1):
        for mode in MODES:
            for size in SIZES:
                for k in (("first","wrapped") if mode=="call" else ("first",)):
                    r,a,b,w,e,lo,used=values(t,mode,size,k)
                    lines.append(f"| {turn} | {mode} | {size} | {k} | {a:.5f} | {b:.5f} | {r:.3f}× | "
                                 f"{w} / {e} / {24-w-e} | {lo:.3f}× | {used} |")
    lines += ["","## Checks and timing boundaries","",
        "There were 1,296 in-memory calls and 1,728 fresh interpreter runs. The latter include imports, "
        "identical JSON parameters, reading the workload file, producing an answer and process exit. "
        "Only the accelerated command imported the accelerator. Input generation, installation and output "
        "verification were outside the clock. The same Apple Silicon Mac ran both passes. Operating system "
        "caches could remain warm. The orders of jobs and methods were reversed within each setting.",
        "",f"Pass one used CPython {h1['version']}. Pass two used {h2['version']}. "
        "These are purpose-written examples of the supported families. An unselected collection of Python "
        "programs can have a different acceptance rate.","",
        "From this directory run the following in a trusted checkout. The first two commands check "
        "the functions and the saved data. The last two collect new measurements in a temporary folder.","",
        "~~~sh","python3 -IBS -bb check.py","python3 -IBS -bb audit.py verify",'work=$(mktemp -d)',
        '"$PY313" -IBS -bb time_call.py --turn 1 --dest "$work/first.jsonl"',
        '"$PY315" -IBS -bb time_call.py --turn 2 --dest "$work/second.jsonl"',"~~~"]
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("report","verify"))
    if p.parse_args().action=="report":
        print(report(),end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes()==report().encode("utf-8")
        print("Verified 1,296 calls and 1,728 launches")
