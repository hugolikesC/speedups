"""Check the two independent launch orders for the table size decision."""
from argparse import ArgumentParser
import json
from math import prod
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cutoff

M=HERE/"measurements"
SLICES={
    "All":lambda s:True,
    "64 by 64":lambda s:s==[64,64],
    "Two tables":lambda s:len(s)==2,
    "Uneven pairs":lambda s:len(set(s))>1,
    "Three or more":lambda s:len(s)>2,
    "Small":lambda s:max(s)<=8 and prod(s)<=256
}


def read(turn,inputs=False):
    lines=(M/f"cut-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==433
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["system"]=="Darwin" and meta["arch"]=="arm64"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert meta["manifest"]==cutoff.confirm.seal(HERE/"boundary")==(HERE/"BOUNDARY.txt").read_text().strip()
    jobs=list(cutoff.specs())
    work={}
    for i,line in zip(cutoff.order(turn),lines[1:]):
        row=json.loads(line)
        job=row["job"]
        code,shape,seed=jobs[i]
        assert row["id"]==i and i not in work
        assert job["code"]==code and job["shape"]==list(shape) and job["seed"]==seed
        if inputs:
            assert cutoff.make(jobs[i])[0]==job
        assert row["sequence"]==cutoff.plan(i,shape,turn)
        assert len(row["sequence"])==len(row["ns"])==9*len(cutoff.methods(shape))
        assert all(type(t) is int and t>0 for t in row["ns"])
        row["t"]={k:median(t for m,t in zip(row["sequence"],row["ns"]) if m==k)
                  for k in cutoff.methods(shape)}
        work[i]=row
    assert sum(len(r["ns"]) for r in work.values())==18072
    return [work[i] for i in range(432)]


def subset(rows,label):
    return [r for r in rows if SLICES[label](r["job"]["shape"])]


def stats(rows,k):
    times=[r["t"] for r in rows if k in r["t"]]
    ratios=[t[k]/t["C"] for t in times]
    c=sum(t["C"] for t in times)
    b=sum(t[k] for t in times)
    w=sum(x>1 for x in ratios)
    tie=ratios.count(1)
    return b/c,w,tie,len(times)-w-tie,min(ratios),max(ratios),c,b


def report(inputs=False):
    both=read(1,inputs),read(2)
    assert cutoff.order(1)==cutoff.order(2)[::-1]
    for a,b in zip(*both):
        assert a["job"]==b["job"] and a["sequence"]==b["sequence"][::-1]
    narrow=[subset(rows,"64 by 64") for rows in both]
    assert all(len(g)==12 for g in narrow)
    repair=all(stats(g,"A")[0]>1 and all(r["t"]["C"]*10<=r["t"]["F"]*11 for r in g) for g in narrow)
    default=repair and all(stats(rows,"F")[7]*95>=stats(rows,"F")[6]*100 for rows in both)
    def show(label,k):
        return " and ".join(f"{stats(subset(rows,label),k)[0]:.3f}×" for rows in both)
    worst,turn,code,full,revised=max((r["t"]["C"]/r["t"]["F"],t,r["job"]["code"],r["t"]["F"],r["t"]["C"])
                                  for t,rows in enumerate(narrow,1) for r in rows)
    text=["# What changed when the small-query limit moved","",
        "[Plan](CUTOFF.md) · [Collector](cutoff.py) · [Verification](cut_audit.py) · "
        "[First pass](measurements/cut-1.jsonl) · [Second pass](measurements/cut-2.jsonl)","",
        f'The old rule took {show("64 by 64","A")} the time of the revised rule on the twelve 64-by-64 jobs. '
        f'The worst result against the fixed scalar method at that size occurred on '
        f'[{code}](boundary/{code}/README.md) in pass {turn}. The fixed method took {full:,} ns. '
        f'The new method took {revised:,} ns, a {(worst-1)*100:.3f}% increase. '
        f'The 10% limit was {"met" if repair else "missed"}.',"",
        f'Across all 432 jobs the fixed scalar method took {show("All","F")} as long. '
        f'For the 96 small jobs it took {show("Small","F")} as long. '
        f'The full recommendation rule {"passed" if default else "failed"}. '
        'The boundary is very close. Clock variation could change the maximum. The original threshold stands for this test.',"",
        "C considers small methods only for tables of at most eight rows each and a product at most 256. "
        "A uses the previous cutoff, B uses the grouped method, F always uses the same scalar solver and "
        "D runs the literal Python comprehension for products up to 4,096. Each job has nine interleaved calls "
        "per eligible method on CPython 3.13 and again on 3.15. Both job and call order reverse. "
        "The 36,144 timed calls on one Apple Silicon Mac all returned exact integers. Timings exclude "
        "imports, parsing and public argument checks. They include the size decision.","",
        "Each ratio divides the rival’s sum of job medians by C’s sum on matching jobs. A ratio over one "
        "favors C. Groups overlap. The low and high columns describe individual jobs.","",
        "| Pass | Group | Rival | Jobs | C ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(both,1):
        for label in SLICES:
            g=subset(rows,label)
            for k in "AFBD":
                ratio,w,t,l,low,high,a,b=stats(g,k)
                text.append(f"| {turn} | {label} | {k} | {w+t+l} | {a/1e6:.4f} | {b/1e6:.4f} | "
                            f"{ratio:.4f}× | {w} | {t} | {l} | {low:.4f}× | {high:.4f}× |")
    for turn,rows in enumerate(both,1):
        text.extend(["",f"## Pass {turn} medians in nanoseconds","",
             "| Formula | Shape | C | A | F | B | D |","| --- | --- | ---: | ---: | ---: | ---: | ---: |"])
        for r in rows:
            name=r["job"]["code"]
            shape=" × ".join(map(str,r["job"]["shape"]))
            values=" | ".join(str(r["t"].get(k,"—")) for k in "CAFBD")
            text.append(f"| [{name}](boundary/{name}/README.md) | {shape} | {values} |")
    return "\n".join(text)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("report","verify"))
    p.add_argument("--inputs",action="store_true")
    opts=p.parse_args()
    result=report(opts.inputs)
    if opts.mode=="verify":
        assert result.encode()==(HERE/"BOUNDARY.md").read_bytes()
        print("Verified 36,144 calls on 432 additional jobs")
    else:
        print(result,end="")
