"""Check the complete assembly of numeric result rows against saved timings."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import replay, BLOCKS, NAMES


def report():
    header,tables=replay()
    def group(turn,section):
        return [r for k,r in tables[turn].items() if k[0]==section]
    def total(turn,section,method):
        return sum(row[method] for row in group(turn,section))
    order=sorted(header["methods"],key=lambda k:total(0,"initial",k))
    selected=next(k for k in order if k in NAMES)
    assert selected=="AY"
    groups=("initial","transfer","stress")
    assert [len(group(0,g)) for g in groups]==[72,100,24]
    comparisons=[]
    for section in groups:
        for control in ("JSON","Standard"):
            x=[]
            for turn in (0,1):
                rows=group(turn,section)
                ratios=[r[control]/r[selected] for r in rows]
                x.append(total(turn,section,control)/total(turn,section,selected))
                split=[sum(v>1 for v in ratios),sum(v==1 for v in ratios),sum(v<1 for v in ratios)]
                comparisons.append(
                    f"| {section} | {control} | {turn+1} | {x[-1]:.3f}× | {median(ratios):.3f}× | "
                    f"{min(ratios):.3f}× | "+" / ".join(map(str,split))+" |")
            assert min(x)>1.1
    n=len(order)*len(tables[0])*BLOCKS*2
    lines=["# Printing matching term numbers directly","",
        "[Plan](PLAN.md) · [Runner](measure.py) · [Encoders](solvers) · [Raw times](measurements) · [Check](audit.py)","",
        "The quickest proposal on the 72 initial tasks in pass one was [AY](solvers/append_AY.go). "
        "It visits only set bits, groups nearby line numbers by their hundreds and writes the last two "
        "digits from a short string. The original approach collects integers for all documents first. "
        "The simpler direct approach uses the Go standard library to append each number.","",
        "The same choice cleared the 1.10× rule on both other groups against both controls. On all 100 "
        "public-file jobs combined, the advantage over the simpler direct encoder was less than 0.1 "
        "millisecond per pass. Program launch and file handling can easily obscure a difference that small. "
        "This comparison starts with a bitmap and ends with a complete JSON byte slice.","",
        "## Results by group","",
        "Initial uses 72 generated search results. Transfer uses 100 results for project files. "
        "Stress uses 48 rows per case, six term counts from 16 to 4,096, and four densities from "
        "completely empty to completely full. JSON means collecting integers and calling encoding/json. "
        "Standard uses strconv.AppendUint directly. The ratio divides the sum of control medians "
        "by the sum of AY medians. Median and minimum are individual ratios. Wins favor AY.","",
        "| Group | Control | Pass | Ratio | Median | Minimum | Wins / ties / losses |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",*comparisons,"",
        "## Time for each group in milliseconds","",
        "Each entry is a sum of job medians. Each median uses seven shuffled blocks. The order is "
        "the ranking on the first initial pass. The second pass reverses the timing order. "
        "The transfer and stress columns played no role in selection.","",
        "| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Stress 1 | Stress 2 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in order:
        label=f"[{k}](solvers/append_{k}.go)" if k in NAMES else f"[{k}](solvers/bench.go)"
        entries=[total(t,g,k)/1e6 for g in groups for t in (0,1)]
        lines.append(f"| {label} | "+" | ".join(f"{x:.5f}" for x in entries)+" |")
    assert header["errors"]=={}
    lines+=["","## Checks","",
        f"All direct encoders passed 4,096 rows at three buffer settings and all methods passed "
        f"the 196 complete jobs. All {n:,} timed outputs matched the independent Python bytes. "
        "Times include creating the result, separators and final newline. They exclude the search "
        "and any system writes. Timings used Go 1.27.5 on one Apple Silicon Mac with one logical "
        "processor. Results on these job sets need not generalise.","",
        "From this directory in a trusted checkout with history, use Python 3.10 or later. "
        "The first command verifies the stored study. The remaining commands collect new timings.","",
        "~~~sh","python3 -IBS -bb audit.py verify",'work=$(mktemp -d)',
        'CGO_ENABLED=0 go build -trimpath -buildvcs=false -o "$work/output" solvers/*.go',
        'python3 -IBS -bb measure.py "$work/output" --dest "$work/new"', "~~~"]
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("report","verify"))
    args=p.parse_args()
    result=report().encode("utf-8")
    if args.action=="report":
        sys.stdout.buffer.write(result)
    else:
        assert (HERE/"RESULTS.md").read_bytes()==result
        print("Verified numeric result encoding on 196 workloads")
