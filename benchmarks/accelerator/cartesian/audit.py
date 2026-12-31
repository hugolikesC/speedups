"""Check the polynomial study and regenerate its tables without collecting times."""
import argparse
from collections import Counter
import json
from math import prod
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirm
import screen

M=HERE/"measurements"
TITLE={"applications":"Familiar","new":"Reserved"}


def read(turn, inputs):
    raw=(M/f"formula-{turn}.jsonl").read_bytes().splitlines()
    assert len(raw)==145
    meta=json.loads(raw[0])
    assert meta["turn"]==turn and meta["python"].startswith({1:"3.13.",2:"3.15."}[turn])
    assert meta["reserved"]==confirm.MANIFEST
    assert meta["arch"]=="arm64" and meta["system"]=="Darwin"
    specs=list(confirm.specs())
    result={}
    for i,line in zip(confirm.schedule(turn),raw[1:]):
        r=json.loads(line)
        j, seq, ns=r["job"],r["sequence"],r["ns"]
        assert j["id"]==i and i not in result
        assert tuple(j[k] for k in ("folder","name","size","seed"))==specs[i]
        assert 1<=len(j["rows"])<=8 and all(type(n) is int and 0<=n<=65536 for n in j["rows"])
        assert prod(j["rows"])==j["choices"] and 1<=j["terms"]<=64
        for key in ("source","answer"):
            assert len(j[key])==64 and len(bytes.fromhex(j[key]))==32
        assert seq==confirm.order(i,specs[i],turn)
        modes=confirm.modes(*specs[i])
        assert Counter(seq)==Counter(modes*7)
        assert all(set(seq[k:k+len(modes)])==set(modes) for k in range(0,len(seq),len(modes)))
        assert len(ns)==len(seq) and all(type(v) is int and v>0 for v in ns)
        r["t"]={k:median(v for v,m in zip(ns,seq) if k==m) for k in modes}
        if inputs:
            assert confirm.input_data(i,specs[i])[0]==j
        result[i]=r
    assert sum(len(r["ns"]) for r in result.values())==3864
    return meta,[result[i] for i in range(144)]


def data(inputs=False):
    assert confirm.seal(HERE/"new")==confirm.MANIFEST
    ranking=screen.rank(M/"development.jsonl",inputs)
    assert [r[1] for r in ranking[:2]]==["BH","CR"]
    meta,a=read(1,inputs)
    other,b=read(2,False)
    assert confirm.schedule(1)==confirm.schedule(2)[::-1]
    for x,y in zip(a,b):
        assert x["job"]==y["job"] and x["sequence"]==y["sequence"][::-1]
    return (a,b),(meta,other),ranking


def stats(rows,k):
    group=[r["t"] for r in rows if k in r["t"]]
    ratios=[t[k]/t["B"] for t in group]
    wins=sum(v>1 for v in ratios)
    ties=ratios.count(1)
    return (sum(t[k] for t in group)/sum(t["B"] for t in group),
            wins,ties,len(group)-wins-ties,min(ratios),max(ratios))


def choose(rows,folder="new",size=None):
    return [r for r in rows if r["job"]["folder"]==folder and (size is None or r["job"]["size"]==size)]


def passed(rs):
    held=choose(rs)
    return (stats(held,"C")[0]>=1 and stats(held,"R")[4]>=1/1.1 and
            all(stats(choose(rs,"new",n),"R")[0]>=2 for n in confirm.SIZES))


def report(inputs=False):
    rr,meta,rank=data(inputs)
    head=[stats(choose(r),"R") for r in rr]
    rival=[stats(choose(r),"C") for r in rr]
    status="met" if all(passed(r) for r in rr) else "missed"
    largest=max(rr[0],key=lambda r:r["job"]["choices"])
    sample=largest["job"]
    i=sample["id"]
    assert sample["folder"]=="applications" and sample["name"]=="BU"
    out=["# Measuring first-use formulas against another shortcut","",
         "[Plan and contract](README.md) · [Pass one](measurements/formula-1.jsonl) · "
         "[Pass two](measurements/formula-2.jsonl) · [Audit](audit.py)","",
         f'On 72 reserved jobs, the general reference took {head[0][0]:.3f}× and '
         f'{head[1][0]:.3f}× as long as the selection. The selection won {head[0][1]} '
         f'and {head[1][1]} of those jobs. The runner-up from development took '
         f'{rival[0][0]:.3f}× and {rival[1][0]:.3f}× the time of the selection. '
         f'The study {status} the full twofold target. That test includes parity with the '
         'runner-up as well as improvements over the straightforward reduction.',"",
         "## What the largest result represents","",
         f'The [lighting example](applications/BU/README.md) contains '
         f'{sum(sample["rows"]):,} input rows across six tables. Its formula covers '
         f'{sample["choices"]:,} possible transitions. '
         f'The selected method returned one integer in {rr[0][i]["t"]["B"]/1e6:.3f} and '
         f'{rr[1][i]["t"]["B"]/1e6:.3f} milliseconds. We never timed a loop over all '
         'those choices. The reference also avoids that loop. The size of the product '
         'cannot be treated as a speed ratio.',"",
         "## Reading the tables","",
         "* B is [BH](python/BH/README.md), selected by the development screen.",
         "* C is [CR](python/CR/README.md), second in that screen.",
         "* R is the [reference](model.py), which expands the expression, sums local products "
         "and saves repeated local sums within the call.",
         "* D is an independent exhaustive evaluator used only on size four. It interprets "
         "the expression tree at every choice. This is a correctness control. A programmer "
         "writing the arithmetic into a loop can avoid much of its overhead.",
         "* X is the hand-specialized solver on a familiar formula. Each has its own linked note.",
         "", f'The two passes used CPython {meta[0]["python"]} and {meta[1]["python"]} '
         "on a single Apple Silicon Mac. All 7,728 calls returned the expected integer. Each "
         "job had seven complete calls per eligible method. The sequence was reversed on "
         "the second pass. Each call pays for its own plan and receives ordinary tuples. "
         "The timer excludes creating the inputs, loading code, starting Python and checking "
         "the result. This is a fresh computation in a running interpreter. Code and data "
         "may already be in memory.", "",
         "Ratios are rival time divided by B time, summed across file medians. Ratios above "
         "one favor B. The extremes and counts compare B separately with each stated rival. "
         "Totals can be dominated by a few expensive jobs.","",
         "| Pass | Set | Size | Rival | Jobs | Ratio | B wins | Ties | Losses | Min | Max |",
         "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rs in enumerate(rr,1):
        for folder in ("new","applications"):
            for size in (None,*confirm.SIZES):
                group=choose(rs,folder,size)
                for k in "CRXD":
                    if k not in group[0]["t"] or k=="D" and size is None:
                        continue
                    r,w,t,l,lo,hi=stats(group,k)
                    out.append(f'| {turn} | {TITLE[folder]} | {size or "All"} | {k} | {w+t+l} | '
                               f'{r:.3f}× | {w} | {t} | {l} | {lo:.3f}× | {hi:.3f}× |')
    out.extend(["","## Original selection","",
                "These are development sums of medians in milliseconds over the first 24 generators. "
                "The confirmation uses different seeds and different sizes.","",
                "| Solver | Size 5 | Size 512 | Size 4096 | Total |",
                "| --- | ---: | ---: | ---: | ---: |"])
    for total,k,parts in rank:
        out.append(f"| [{k}](python/{k}/README.md) | " + "".join(f"{v/1e6:.3f} | " for v in parts)
                   +f"{total/1e6:.3f} |")
    for turn,rs in enumerate(rr,1):
        out.extend(["",f"## Pass {turn} medians in microseconds","",
                    "| Set | Job | Size | Rows | Choices | Terms | B | C | R | D | Specialist | X |",
                    "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |"])
        for r in rs:
            j,t=r["job"],r["t"]
            folder,k=j["folder"],j["name"]
            x=confirm.ASSIGNED[k]
            label=f"[{x}](specialists/{x}/README.md)" if "X" in t else "—"
            def fmt(m):
                return f"{t[m]/1000:.3f}" if m in t else "—"
            out.append(f'| {TITLE[folder]} | [{k}]({folder}/{k}/README.md) | {j["size"]} | '
                       f'{sum(j["rows"])} | {j["choices"]:,} | {j["terms"]} | '
                       + "".join(fmt(m)+" | " for m in "BCRD") + label+" | "+fmt("X")+" |")
    return "\n".join(out)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("verify","report"))
    parser.add_argument("--inputs",action="store_true")
    opts=parser.parse_args()
    text=report(opts.inputs)
    if opts.mode=="verify":
        assert (HERE/"RESULTS.md").read_bytes()==text.encode()
        print("Verified 7,728 confirmation calls and 5,184 development readings.")
    else:
        print(text,end="")
