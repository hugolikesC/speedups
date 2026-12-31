"""Verify the held-out component trials without running a benchmark."""
import argparse
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import parts_confirm as c
import parts
import audit


def read(turn,inputs=False):
    name="one" if turn==1 else "two"
    records=(c.M/f"parts-{name}.jsonl").read_bytes().splitlines()
    assert len(records)==145
    meta=json.loads(records[0])
    assert meta["turn"]==turn and meta["manifest"]==(HERE/"PARTS.txt").read_text().strip()
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert meta["system"]=="Darwin" and meta["arch"]=="arm64"
    specs=list(c.specs())
    jobs={}
    for i,line in zip(c.order(turn),records[1:]):
        row=json.loads(line)
        j=row["job"]
        assert i==row["id"] and i not in jobs
        code,n,seed=specs[i]
        assert (j["name"],j["n"],j["seed"])==specs[i]
        assert audit.stamp(j["source"]) and audit.stamp(j["answer"])
        assert 2<=j["count"]<=5 and j["choices"]==n**j["count"]
        key="parse" if n==0 else parts.band((range(n),)*j["count"])
        assert j["key"]==key
        assert row["sequence"]==c.plan(i,n,turn)
        assert len(row["ns"])==11*len(c.methods(n))
        assert all(type(x) is int and x>0 for x in row["ns"])
        row["t"]={k:median(x for m,x in zip(row["sequence"],row["ns"]) if m==k) for k in c.methods(n)}
        if inputs:
            assert c.build(specs[i])[0]==j
        jobs[i]=row
    assert sum(len(r["ns"]) for r in jobs.values())==5280
    return meta,[jobs[i] for i in range(144)]


def data(inputs=False):
    c.validate()
    parts.rank(c.M/"parts-313.jsonl",inputs)
    a,x=read(1,inputs)
    b,y=read(2)
    assert c.order(1)==c.order(2)[::-1]
    for i,j in zip(x,y):
        assert i["job"]==j["job"] and i["sequence"]==j["sequence"][::-1]
    return (a,b),(x,y)


def group(rows,n):
    return [r for r in rows if r["job"]["n"]==n] if n is not None else [r for r in rows if r["job"]["n"]]


def stat(rows,n,k):
    subset=group(rows,n)
    key="A" if n!=0 else "P"
    ratio,w,t,l,lo,hi=audit.stats(subset,k,key)
    a=sum(r["t"][key] for r in subset)
    b=sum(r["t"][k] for r in subset)
    return ratio,w,t,l,lo,hi,a,b


def render(inputs=False):
    (m,n),both=data(inputs)
    def pair(size,key="B"):
        return " and ".join(f"{stat(rows,size,key)[0]:.3f}×" for rows in both)
    def passes(ns,k):
        for rows in both:
            for size in ns:
                ratio,_,_,_,lo,*_=stat(rows,size,k)
                if ratio<2 or lo<10/11:
                    return False
        return True
    parser="met" if passes((0,),"R") else "missed"
    solver="met" if passes(c.TEST_SIZES,"B") else "missed"
    tally=[stat(rs,None,"B")[1] for rs in both]
    hits=f"{tally[0]} of 120 new calculation jobs on both passes" if tally[0]==tally[1] else f"{tally[0]} and {tally[1]} of 120 jobs"
    small_cross=[]
    for rs in both:
        took=group(rs,64)
        slow=[r["job"]["name"] for r in took if r["job"]["count"]==2]
        assert len(slow)==6
        assert all(r["t"]["A"]>r["t"]["B"] for r in took if r["job"]["count"]==2)
        small_cross.append(max(r["t"]["A"]/r["t"]["B"] for r in took))
    lines=["# What the cost of selection changed", "",
        "[Plan and development results](COMPONENTS.md) · [Fixed methods](parts_confirm.py) · "
        "[First pass](measurements/parts-one.jsonl) · [Second pass](measurements/parts-two.jsonl) · "
        "[Audit](parts_audit.py)", "",
        f'A beat the previous reducer B on {hits}, with a ratio of sums '
        f'of {pair(None)}. The selection rule {solver} the predefined twofold requirement. One fixed '
        f'scalar solver, F, took {pair(None,"F")} the aggregate time of selection. This reverses the '
        'impression given by counting the individual wins alone.', "",
        f'All six 64-by-64 problems went to a small-job solver and took longer than B on both passes. '
        f'The worst slowdowns in the 64-row group were {small_cross[0]:.2f}× and {small_cross[1]:.2f}×. '
        'Development used three- and four-table formulas, and small products there often meant very few '
        'rows in each table. The count cutoff admitted two fairly long tables at its upper limit. '
        'All 72 literal Python loops at one, two and four rows per table finished sooner than A on both passes.', "",
        f'On 24 valid new expressions, the existing syntax reader R took {pair(0,"R")} the total time '
        f'of the narrow reader P. P {parser} the same target on these expressions. It assumes valid '
        'inputs and omits validation. It cannot be substituted as the public gate for arbitrary text.', "",
        f'All 10,560 timed results agreed with the expected answers. The experiment ran on one arm64 Mac '
        f'using CPython {m["python"]} and {n["python"]} with reversed order. Times are for one call after '
        'import, with no application state reused. Parsing and calculation are timed separately. '
        'The [whole-command study](RESULTS.md) includes the other costs.', "",
        "## What each method did", "",
        "* A counts candidate combinations and chooses one reducer on each call. It receives parsed inputs.",
        "* B uses the previous independent or grouped path on those inputs.",
        "* F always uses the BU scalar reducer. D executes the matching literal Python comprehension.",
        "* P and R parse a valid expression once. Neither evaluates the arithmetic.", "",
        "The table gives sums of medians over 11 calls per job. The first time is A for calculations "
        "or P for parsing. The ratio is the second time divided by the first. Ratios above one favor "
        "A or P. The twofold requirement applies to each size and both passes, with no loss over 10%.", "",
        "| Pass | Rows | Rival | Jobs | First µs | Rival µs | Ratio | Wins | Ties | Losses | Min | Max |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rs in enumerate(both,1):
        for size in (0,None,*c.TEST_SIZES):
            methods="R" if size==0 else "BFD" if size and size<=4 else "BF"
            tag="reader" if size==0 else size or "all"
            for k in methods:
                r,w,t,l,lo,hi,a,b=stat(rs,size,k)
                if k=="D":
                    assert w+t==0
                lines.append(f"| {turn} | {tag} | {k} | {w+t+l} | {a/1000:.3f} | {b/1000:.3f} | "
                             f"{r:.3f}× | {w} | {t} | {l} | {lo:.3f}× | {hi:.3f}× |")
    for turn,rs in enumerate(both,1):
        lines.extend(["",f"## Pass {turn} in microseconds","",
            "| Job | Rows | Tables | Method | A or P | B or R | F | D |",
            "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |"])
        for r in rs:
            j,t=r["job"],r["t"]
            name=j["name"]
            label=j["n"] or "reader"
            code=c.CHOICES[j["key"]]
            cols=[]
            for mode in ("ABFD" if j["n"] else "PRFD"):
                cols.append(f"{t[mode]/1000:.3f}" if mode in t else "—")
            lines.append(f'| [{name}](reserved/{name}/README.md) | {label} | {j["count"]} | '
                         +f'{code} | '+" | ".join(cols)+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("report","verify"))
    p.add_argument("--inputs",action="store_true")
    opts=p.parse_args()
    result=render(opts.inputs)
    if opts.mode=="verify":
        assert (HERE/"SELECTION.md").read_bytes()==result.encode()
        print("Verified the 10,560 reader and calculation calls, selection and table.")
    else:
        print(result,end="")
