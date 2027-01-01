"""Rebuild the timing tables from shuffled blocks, inputs and earlier job identities."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import launch
import earlier

NAMES={"loop":"Python loop","python":"Python formula","specialist":"Python tailored",
       "compiled":"Go tailored","original":"Packet 1.2"}
VERSIONS=("313","315")
BINARY="19ef9adeb280e6831684a42c20331ebb35eb19c2393e8d051ea5bbd335b934bd"


def cost(rows,name):
    return sum(x[name] for x in rows)


def ratio(rows,name):
    return cost(rows,name)/cost(rows,"packet")


def display(rows,name):
    marks=Counter((x[name]>x["packet"])-(x[name]<x["packet"]) for x in rows)
    low=min(rows,key=lambda x:x[name]/x["packet"])
    return (f"{cost(rows,name)/1e6:.5f} | {cost(rows,'packet')/1e6:.5f} | {ratio(rows,name):.4f}× | "
            f"{marks[1]}/{marks[0]}/{marks[-1]} | {low[name]/low['packet']:.4f}× ({low['key']})")


def report():
    lines=["# Full comparison for Packet 1.3","",
        "[Plan](../WHOLE.md) · [Earlier jobs](EARLIER.md) · [Raw observations](measurements) · [Audit](audit.py)","",
        "All ratios divide the sum of control medians by the sum of Packet 1.3 medians. A larger ratio favors "
        "Packet. Times are in milliseconds. W/T/L counts individual median wins, ties and losses for Packet. "
        "The minimum is the lowest individual ratio and its job label. A pass reuses no answers. "
        "Each pass has 24 planning questions with six questions per arithmetic family.",""]
    versions={}
    data={}
    ident=None
    for version in VERSIONS:
        for turn in (1,2):
            h,records=launch.replay(version,turn)
            if ident is None:
                ident=h["binaries"]
            assert h["binaries"]==ident and ident["speedups-packet"]==BINARY
            assert h["python"]==versions.setdefault(version,h["python"])
            data[version,turn]=records
    lines.extend(["## First call on 24 questions","",
        "The general tool reads the formula and parameters. The three Python comparisons and the two compiled "
        "comparisons all have separate launches. In memory, both compiled calculations use the same time source "
        "and caller. The Python interpreter and imports are ready. A gain requires 1.10× in both passes before rounding.",
        "","| Python | Boundary | Size | Control | Pass 1 | Pass 2 | Gain |",
        "| --- | --- | --- | --- | ---: | ---: | --- |"])
    for v in VERSIONS:
        for mode in ("launch","call"):
            for size in launch.SIZES:
                rows=[[x for (m,_,s),x in data[v,t].items() if m==mode and s==size] for t in (1,2)]
                assert all(len(r)==24 for r in rows)
                for name in ("loop","python","specialist","compiled"):
                    nums=[ratio(r,name) for r in rows]
                    gain="Yes" if min(nums)>=1.1 else "No"
                    lines.append(f"| {versions[v]} | {mode} | {size} | {NAMES[name]} | {nums[0]:.4f}× | {nums[1]:.4f}× | {gain} |")
    lines.extend(["","## Earlier operations","",
        "Same input bytes and answers as the earlier release. Each row compares five blocks on each job. "
        "A positive time change means the new version took longer. Legacy includes one request or a packet of earlier jobs.",
        "","| Group | Pass | Jobs | 1.2 ms | 1.3 ms | Ratio | W/T/L | Minimum | Change |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |"])
    count=0
    for group in earlier.GROUPS:
        for turn in (1,2):
            h,rows=earlier.replay(group,turn)
            assert h["binaries"]==[earlier.PRIOR,BINARY]
            change=100*(1/ratio(rows,"original")-1)
            count+=len(rows)*2*earlier.BLOCKS
            lines.append(f"| {group} | {turn} | {len(rows)} | {display(rows,'original')} | {change:+.2f}% |")
    assert count==3840
    for mode in ("launch","call"):
        lines.extend(["","## "+("From process launch to exit" if mode=="launch" else "With inputs in memory"),"",
            "| Python | Pass | Size | Family | Control | Control ms | Packet ms | Ratio | W/T/L | Minimum |",
            "| --- | ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |"])
        for v in VERSIONS:
            for size in launch.SIZES:
                for kind in ("All",*launch.FAMILIES):
                    for name in ("loop","python","specialist","compiled"):
                        for t in (1,2):
                            rows=[x for (m,_,s),x in data[v,t].items()
                                  if m==mode and s==size and kind in ("All",x["kind"])]
                            assert len(rows)==(24 if kind=="All" else 6)
                            lines.append(f"| {versions[v]} | {t} | {size} | {kind} | {NAMES[name]} | {display(rows,name)} |")
    print("Verified 4,320 first-launch measurements, 4,320 in-memory measurements and 3,840 earlier launches")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("verify","write"))
    args=parser.parse_args()
    output=report()
    dest=HERE/"TABLES.md"
    if args.mode=="write":
        dest.write_text(output,encoding="utf-8")
    else:
        assert dest.read_text(encoding="utf-8")==output
