"""Replay the separate development and further comparisons of a Python wrapper."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measure import replay,SIZES,MODES


def compare(data,group,setting,size,control="original",method="first",kind=None):
    rows=[v for (g,m,k,s),v in data.items() if g==group and setting==m and size==s and (kind is None or v["kind"]==kind)]
    assert len(rows)==(24 if kind is None else 6)
    original=[r[control] for r in rows]
    first=[r[method] for r in rows]
    wins=sum(x<y for x,y in zip(first,original))
    ties=sum(x==y for x,y in zip(first,original))
    return dict(a=mean(original)/1e6,b=mean(first)/1e6,ratio=sum(original)/sum(first),
                worst=min(x/y for x,y in zip(original,first)),wins=wins,ties=ties,losses=len(rows)-wins-ties,
                handled=sum(r["route"]!="original" for r in rows))


def launches(tables,size,group="further",control="original"):
    return [compare(d,group,m,size,control) for m in MODES[1:] for d in tables]


def spread(rows):
    scores=[r["ratio"] for r in rows]
    return f"{min(scores):.2f}× to {max(scores):.2f}×"


def report():
    (h1,t1),(h2,t2)=map(replay,(1,2))
    assert h1["sources"]==h2["sources"]
    tables=t1,t2
    inmem=[compare(d,"further","call","large") for d in tables]
    big=launches(tables,"large")
    mid=launches(tables,"medium")
    small=launches(tables,"small")
    lines=["# What an ordinary loop costs after analysis","",
        "[Selection plan](PLAN.md) · [Use the decorator](../../../../docs/loops.md) · "
        "[Previous results](../RESULTS.md) · [New functions](../further) · "
        "[Runner](measure.py) · [Records](measurements)","",
        f"On 24 further functions the ordinary programs took {spread(big)} as long from a fresh "
        f"launch on the largest mix. The lowest middle ratio, {min(r['ratio'] for r in mid):.3f}×, "
        "fell just below the target. "
        f"Tiny jobs returned to the original function after analysis. Their ratios of {spread(small)} "
        f"include that extra work.","",
        f"With the interpreter and library modules already loaded, the large ordinary jobs took "
        f"{inmem[0]['ratio']:.1f}× and {inmem[1]['ratio']:.1f}× as long as creating and applying a wrapper. "
        f"Each pass selected shortcuts for {inmem[0]['handled']} of 24 large jobs. "
        "No result was carried between calls. These functions were written to cover supported arithmetic. "
        "The results do not estimate how many functions in an arbitrary Python project would benefit.","",
        "## New functions from launch through exit","",
        "The control is the unmodified function. A ratio above one favors the wrapper. "
        "Require at least 1.10× for each of the four launch settings before recommending a size.","",
        "| Size | Empty first | Empty second | Prepared first | Prepared second | Meets rule |",
        "| --- | ---: | ---: | ---: | ---: | --- |"]
    for size in SIZES:
        rows=launches(tables,size)
        label="Yes" if all(x["ratio"]>=1.10 for x in rows) else "No"
        lines.append("| "+size+" | "+" | ".join(f"{r['ratio']:.3f}×" for r in rows)+" | "+label+" |")
    lines += ["","Small, medium and large refer to 8, 200,000 and 1,000,000 iterations. For the six grids "
             "the corresponding dimensions are 3 × 4, 640 × 480 and 1,600 × 1,200. The other eighteen "
             "functions cover a changing price, a rounded quantity or two competing rounded schedules.","",
             "## Differences by calculation","",
             "Each row covers six functions on the new set. Wins are individual medians in the four launch "
             "settings combined, for a total of 24 comparisons per row. The lowest ratio is the worst "
             "individual outcome, including any fallback.","",
             "| Size | Calculation | Aggregate range | Wins / ties / losses | Worst |",
             "| --- | --- | ---: | ---: | ---: |"]
    for size in SIZES:
        for family in ("rate","rounded","paired","grid"):
            rows=[compare(d,"further",m,size,kind=family) for m in MODES[1:] for d in tables]
            counts=" / ".join(str(sum(r[k] for r in rows)) for k in ("wins","ties","losses"))
            lines.append(f"| {size} | {family} | {spread(rows)} | {counts} | {min(r['worst'] for r in rows):.3f}× |")
    lines += ["","## Complete measurements","",
        "Each time is the mean of 24 per-input medians in milliseconds. Each median uses three timings. "
        "Ratios use sums of medians. First includes analysis and wrapper creation. Wrapped reuses the "
        "analysis for that function, with the same checks on the current arguments. The original column "
        "uses the function with no wrapper. The initial wrapper column appears only on the development set.","",
        "The in-memory clock starts with the imports complete. Command times include launch, reading "
        "the same module and JSON parameters, importing the accelerator on the wrapped side, producing "
        "one exact answer and collecting the process. Files could remain in memory. Installation, making "
        "fixtures, preparing bytecode and verifying the output were outside the measurement. "
        "A tiny clock reading can have high relative variation."]
    for group in ("further","transfer"):
        lines += ["", "### "+("Further examples" if group=="further" else "Prior examples used for development"),""]
        if group=="transfer":
            lines += ["The previous [descending example](../transfer/AY/workload.py) loses the oversized "
                "constant when the terms are added starting at the low end. The earlier wrapper called "
                "the original function on that example. This comparison measures the combined change, "
                "including the lower import cost. Do not attribute the total to either change alone.",""]
        lines += ["| Pass | Setting | Size | Original ms | First ms | Wrapped ms | Initial wrapper ms | "
                  "Original / first | Initial / first | First wins / ties / losses | Worst | Shortcuts |",
                  "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for turn,d in enumerate(tables,1):
            for mode in MODES:
                for size in SIZES:
                    if group=="transfer" and size=="small":
                        continue
                    r=compare(d,group,mode,size)
                    wrapped=old=oldratio="—"
                    if mode=="call":
                        wrapped=f"{compare(d,group,mode,size,method='wrapped')['b']:.5f}"
                    if group=="transfer":
                        init=compare(d,group,mode,size,control="initial")
                        old=f"{init['a']:.5f}"
                        oldratio=f"{init['ratio']:.3f}×"
                    lines.append(f"| {turn} | {mode} | {size} | {r['a']:.5f} | {r['b']:.5f} | {wrapped} | "
                                 f"{old} | {r['ratio']:.3f}× | {oldratio} | {r['wins']} / {r['ties']} / {r['losses']} | "
                                 f"{r['worst']:.3f}× | {r['handled']} |")
    lines += ["","## Verification","",
        f"The 2,448 calls in memory and 3,456 fresh processes ran on one Apple Silicon Mac with "
        f"CPython {h1['version']} and {h2['version']}. The second pass reversed both the job and method "
        "orders within each setting. Each timed answer was compared with the original function. "
        "The separate [checks](check_new.py) also compare independent small calculations, exceptions, "
        "return types and changes to argument containers. They repeat compatibility cases without "
        "the small-input cutoff to expose errors that this cutoff could otherwise hide.","",
        "Run these commands in a trusted checkout. The first two use no new timings. For fresh results "
        "supply the paths to Python 3.13 and 3.15.","",
        "~~~sh","python3 -IBS -bb check_new.py","python3 -IBS -bb audit.py verify",'work=$(mktemp -d)',
        '"$PY313" -IBS -bb measure.py --turn 1 --dest "$work/first.jsonl"',
        '"$PY315" -IBS -bb measure.py --turn 2 --dest "$work/second.jsonl"',"~~~"]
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
        print("Verified 2,448 calls and 3,456 fresh launches")
