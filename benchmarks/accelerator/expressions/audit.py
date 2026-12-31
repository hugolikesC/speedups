"""Check the mixed-comparison study and regenerate its tables without collecting times."""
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
    raw=(M/f"expr-{turn}.jsonl").read_bytes().splitlines()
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
        assert 0<=j["groups"]<=j["rows"][0] and 0<=j["groups"]<=j["matches"]<=j["choices"]
        assert prod(j["rows"])==j["choices"] and 1<=j["terms"]<=16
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
    assert sum(len(r["ns"]) for r in result.values())==3360
    return meta,[result[i] for i in range(144)]


def data(inputs=False):
    assert confirm.seal(HERE/"new")==confirm.MANIFEST
    ranking=screen.rank(M/"development.jsonl",inputs)
    assert [r[1] for r in ranking[:2]]==["AS","BT"]
    meta,a=read(1,inputs)
    other,b=read(2,False)
    assert confirm.schedule(1)==confirm.schedule(2)[::-1]
    for x,y in zip(a,b):
        assert x["job"]==y["job"] and x["sequence"]==y["sequence"][::-1]
    return (a,b),(meta,other),ranking


def stats(rows,k):
    group=[r["t"] for r in rows if k in r["t"]]
    ratios=[t[k]/t["A"] for t in group]
    wins=sum(v>1 for v in ratios)
    ties=ratios.count(1)
    return (sum(t[k] for t in group)/sum(t["A"] for t in group),
            wins,ties,len(group)-wins-ties,min(ratios),max(ratios))


def choose(rows,folder="new",size=None):
    return [r for r in rows if r["job"]["folder"]==folder and (size is None or r["job"]["size"]==size)]


def passed(rs):
    held=choose(rs)
    return (stats(held,"B")[0]>=1 and stats(held,"R")[4]>=1/1.1 and
            all(stats(choose(rs,"new",n),"R")[0]>=2 for n in confirm.SIZES))


def report(inputs=False):
    rounds,meta,rank=data(inputs)
    status="met" if all(map(passed,rounds)) else "missed"
    totals=[[stats(choose(rs),k)[0] for k in "RB"] for rs in rounds]
    record=max(rounds[0],key=lambda r:r["job"]["matches"])
    j=record["job"]
    i=j["id"]
    k=j["name"]
    folder=j["folder"]
    out=["# One formula with equality and threshold conditions","",
         "[Plan and example](README.md) · [First readings](measurements/expr-1.jsonl) · "
         "[Reverse readings](measurements/expr-2.jsonl) · [Verification](audit.py)","",
         f'Over 72 reserved jobs, the per-term reduction took {totals[0][0]:.3f}× and '
         f'{totals[1][0]:.3f}× the time of the selected solver. The other finalist took '
         f'{totals[0][1]:.3f}× and {totals[1][1]:.3f}× the selected solver’s time. '
         f'The study {status} the full twofold target. It requires all three reserved sizes '
         'to clear 2× against the per-term reduction in both passes, no reserved job to '
         'slow down by more than 10% against it, and the selected algorithm to at least '
         'match the other finalist in total on each reserved pass.',"",
         f'The largest match count occurred on [{k}]({folder}/{k}/README.md) at size {j["size"]:,}. '
         f'Its {sum(j["rows"]):,} input rows allow {j["choices"]:,} possible selections. '
         f'{j["matches"]:,} satisfy every condition. The final answer contains {j["groups"]:,} '
         f'groups. The selected solver took {rounds[0][i]["t"]["A"]/1e6:.3f} ms and '
         f'{rounds[1][i]["t"]["A"]/1e6:.3f} ms. No large exhaustive loops were timed or extrapolated.',"",
         "## Methods","",
         "* A is [AS](python/AS/README.md), the development selection.",
         "* B is [BT](python/BT/README.md), second in the initial ranking.",
         "* R is the [reference](model.py). It separately evaluates the count and each "
         "distributed term, with child summaries, binary search and cumulative sums.",
         "* D enumerates every possible row selection and interprets the tree. It was used "
         "only at size four. It checks correctness and is slower than a direct Python "
         "expression can be.", "",
         f'The two passes used CPython {meta[0]["python"]} and {meta[1]["python"]} on one '
         "Apple Silicon Mac. Each of the 6,720 calls returned the exact sorted groups, "
         "counts and totals. The clock includes planning, reading already prepared Python "
         "tuples, computing the result and ordering it. Interpreter startup, imports, "
         "generating data, validating inputs and checking outputs are outside it. The "
         "second pass reverses job order and all calls within each job. No indexes or "
         "plans survive from one call to another. The interpreter can be warm.", "",
         "Ratios divide each rival’s sum of per-job medians by the corresponding sum for A. "
         "Values above one favor A. Each median uses seven observations. The win and loss "
         "columns refer to A. The smallest and largest ratios compare individual jobs.","",
         "| Pass | Set | Size | Rival | Jobs | Ratio | A wins | Ties | Losses | Min | Max |",
         "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rs in enumerate(rounds,1):
        for group in ("new","applications"):
            for size in (None,*confirm.SIZES):
                section=choose(rs,group,size)
                for cmp in ("BRD" if size==4 else "BR"):
                    r,w,t,l,lo,hi=stats(section,cmp)
                    out.append(f'| {turn} | {TITLE[group]} | {size or "All"} | {cmp} | {w+t+l} | '
                               f'{r:.3f}× | {w} | {t} | {l} | {lo:.3f}× | {hi:.3f}× |')
    out.extend(["","## Checking the thresholds",""])
    for turn,rs in enumerate(rounds,1):
        reserved=choose(rs)
        ratio=stats(reserved,"B")[0]
        bound=[r for r in reserved if r["t"]["A"]*10>r["t"]["R"]*11]
        misses=[str(size) for size in confirm.SIZES if stats(choose(rs,"new",size),"R")[0]<2]
        out.append(f'* Pass {turn} had B/A of {ratio:.5f}×. The sizes below 2× were '
                   f'{", ".join(misses) or "none"}. There were {len(bound)} reserved jobs '
                   'where A took over 10% longer than R.')
        for r in bound:
            x,t=r["job"],r["t"]
            out.append(f'  * [{x["name"]}](new/{x["name"]}/README.md) at size {x["size"]} '
                       f'took {t["A"]/1000:.3f} µs compared with {t["R"]/1000:.3f} µs.')
    out.extend(["","## Development selection","",
                "Sums of per-job medians are in milliseconds on the first 24 generators. "
                "The confirmation used separate sizes and seeds.","",
                "| Solver | Size 4 | Size 384 | Size 3072 | Total |",
                "| --- | ---: | ---: | ---: | ---: |"])
    for total,k,parts in rank:
        out.append(f"| [{k}](python/{k}/README.md) | " + "".join(f"{v/1e6:.3f} | " for v in parts)
                   +f"{total/1e6:.3f} |")
    for turn,rs in enumerate(rounds,1):
        out.extend(["",f"## Pass {turn} medians in microseconds","",
                    "| Set | Job | Size | Rows | Choices | Matches | Groups | Terms | A | B | R | D |",
                    "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for r in rs:
            j,t=r["job"],r["t"]
            folder,k=j["folder"],j["name"]
            def fmt(m):
                return f"{t[m]/1000:.3f}" if m in t else "—"
            out.append(f'| {TITLE[folder]} | [{k}]({folder}/{k}/README.md) | {j["size"]} | '
                       f'{sum(j["rows"])} | {j["choices"]:,} | {j["matches"]:,} | '
                       f'{j["groups"]} | {j["terms"]} | '+"".join(fmt(m)+" | " for m in "ABR")+fmt("D")+" |")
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
        print("Verified 6,720 confirmation calls and 5,184 development readings.")
    else:
        print(text,end="")
