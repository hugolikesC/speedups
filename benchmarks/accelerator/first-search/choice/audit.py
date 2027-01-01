"""Reproduce the first-call selector comparison and verify the chosen source."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from folders import replay,METHODS,SIZES
from decision import select, RULES, BLOCKS


def report():
    order,totals,lower,errors=select()
    assert not errors and order[0]=="BY"
    head,tables=replay()
    assert head["methods"]==list(METHODS)
    assert not head["errors"]
    fixed=METHODS[1:4]
    summary=[]
    entire=[]
    for k in [s[-1] for s in SIZES]+[None]:
        label="All" if k is None else f"{k:,}"
        for t,table in enumerate(tables):
            rows=[r for tag,r in table.items() if k is None or tag[3]==k]
            assert len(rows)==(96 if k is None else 24)
            cost={key:sum(r[key] for r in rows) for key in METHODS}
            best=min(fixed,key=cost.get)
            for name,source in (("Original","Prior"),(f"Best fixed ({best})",best),("Simple","Simple"),("Hindsight",None)):
                base=[r[source] if source else min(r[x] for x in fixed) for r in rows]
                ratios=[v/r["Choice"] for v,r in zip(base,rows)]
                split=[sum(v>1 for v in ratios),sum(v==1 for v in ratios),sum(v<1 for v in ratios)]
                summary.append(f"| {label} | {t+1} | {name} | {sum(base)/cost['Choice']:.3f}× | "
                               f"{median(ratios):.3f}× | {min(ratios):.3f}× | "+" / ".join(map(str,split))+" |")
            entire.append(f"| {label} | {t+1} | "+" | ".join(f"{cost[key]/1e6:.3f}" for key in METHODS)+" |")
    lines=["# A first-call choice between three literal search methods","",
        "[Plan](PLAN.md) · [Decision rules](solvers) · [Folders](transfer) · [Observations](measurements) · [Audit](audit.py)","",
        "Across the 96 new jobs, the original Speedfind search took **1.499× and 1.501× as long** "
        "as choosing and running a matcher. The fastest fixed matcher in aggregate, the trie, took "
        "1.054× and 1.057× as long. The new choice cleared the 1.10× rule against the original at "
        "64, 256 and 1,024 terms. It did not clear that rule against the fastest fixed matcher at "
        "any size or on the whole set. These times include preparing each search from raw bytes "
        "already in memory. They exclude file reads and program launch.","",
        "The selected [BY rule](solvers/choose_BY.go) inspects up to 64 term lengths, final pairs "
        "and initial bytes. It can choose a strided filter, a trie or a two-byte filter. This is a "
        "decision rule. The original matcher also had the code BY in a [different study](../RESULTS.md). "
        "The simpler rule picks the trie from 256 terms and uses strides below that. At 256 terms the "
        "simple rule spent 17.6% and 18.0% more time than the selection. Always using strides at "
        "that size was quicker still.","",
        "## Observed times including the decision","",
        "Each entry is the sum of 24 per-job medians in milliseconds, or 96 for the total. "
        "Each median uses seven blocks. The second pass reversed job and method order. All "
        "six alternatives had to match 1,259 checks and all 96 jobs. Python byte membership gave "
        "the reference answers. All 8,064 timed results were checked again after timing.","",
        "| Terms | Pass | Choice | Stride | Trie | Pairs | Simple | Original |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",*entire,"",
        "## Reversals","",
        "Above one favors the selected BY rule. Ratio divides summed medians, while median and "
        "minimum describe individual jobs. Best fixed uses one matcher per group and pass. "
        "Hindsight uses the lowest fixed time on each input. It is not a selectable implementation.","",
        "| Terms | Pass | Control | Ratio | Median | Minimum | Wins / ties / losses |",
        "| ---: | ---: | --- | ---: | ---: | ---: | --- |",*summary,"",
        "## Selection on the 268 earlier tasks","",
        "We added the median cost of each choice to the [recorded search time](../further/RESULTS.md) "
        "for its chosen method. These are estimates in milliseconds, ordered by pass one. Decision "
        "time is included in each estimate and shown again in microseconds for all 268 jobs. A clock "
        "reading shorter than a tick could be zero. All choices were deterministic and preserved "
        "inputs. The very close estimates for the top rules give little reason to prefer one without "
        "a separate test. The sums for an ideal choice with hindsight and no decision cost were "
        f"{lower[0]/1e6:.3f} and {lower[1]/1e6:.3f} ms.","",
        "| Rule | Estimate 1 ms | Estimate 2 ms | Decisions 1 µs | Decisions 2 µs | Stride / trie / pairs |",
        "| --- | ---: | ---: | ---: | ---: | --- |"]
    for key in order:
        a,b=[table[key] for table in totals]
        assert a[2:]==b[2:] and sum(a[2:])==268
        link="bench.go" if key in RULES[:4] else f"choose_{key}.go"
        lines.append(f"| [{key}](solvers/{link}) | {a[0]/1e6:.5f} | {b[0]/1e6:.5f} | "
                     f"{a[1]/1e3:.3f} | {b[1]/1e3:.3f} | "+" / ".join(map(str,a[2:]))+" |")
    lines+=["","## Reproduce","",
        "These inputs are synthetic. The two passes ran on one Apple Silicon Mac with Go 1.27.5 "
        "using one logical processor. In a trusted checkout with Git history, the first command "
        "uses Python 3.10 or later to verify recorded identities and selection and regenerate this "
        "report. The rest collect new measurements and can select a different method.","",
        "~~~sh","python3 -IBS -bb audit.py verify",'work=$(mktemp -d)',
        'CGO_ENABLED=0 go build -trimpath -buildvcs=false -o "$work/decide" solvers/*.go',
        'python3 -IBS -bb decision.py "$work/decide" "$work/new"',
        'python3 -IBS -bb assemble.py "$work/test" --selection "$work/new"',
        'python3 -IBS -bb folders.py "$work/test" --dest "$work/new"', "~~~"]
    source=(HERE/"solvers"/"choose_BY.go").read_bytes()
    assert (HERE.parent/"command"/"stream"/"decision.go").read_bytes().startswith(source)
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("report","verify"))
    args=p.parse_args()
    content=report().encode("utf-8")
    if args.action=="report":
        sys.stdout.buffer.write(content)
    else:
        assert (HERE/"RESULTS.md").read_bytes()==content
        print("Verified 28 rules and 8,064 timed searches including the decision")
