"""Recheck the two passes of bounded numeric readers."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cases

METHODS=["Base",*cases.NAMES]


def read(turn):
    lines=(HERE/"measurements"/f"read-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==192
    rows={}
    for raw in lines:
        r=json.loads(raw)
        key=r["Kind"],r["Name"],r["Case"]
        assert key not in rows and key[0] in ("sum","step") and key[1] in cases.NAMES
        assert type(r["Valid"]) is bool and len(bytes.fromhex(r["Hash"]))==32
        blocks=5 if r["Valid"] else 1
        assert len(r["Order"])==len(r["Times"])==blocks*len(METHODS)
        for offset in range(blocks):
            assert sorted(r["Order"][13*offset:13*(offset+1)])==sorted(METHODS)
        assert all(type(ns) is int and ns>=0 for ns in r["Times"])
        r["t"]={k:median(t for j,t in zip(r["Order"],r["Times"]) if j==k) for k in METHODS}
        rows[key]=r
    assert Counter((r["Kind"],r["Valid"]) for r in rows.values())==Counter(
        {(k,v):48 for k in ("sum","step") for v in (False,True)})
    assert sum(len(r["Times"]) for r in rows.values())==7488
    return rows


def report(inputs=False):
    a,b=read(1),read(2)
    assert list(a)==list(reversed(b))
    for key in a:
        assert a[key]["Order"]==b[key]["Order"][::-1]
        assert all(a[key][k]==b[key][k] for k in ("Hash","Size","Valid"))
    if inputs:
        for row in cases.cases():
            r=a[row["kind"],row["name"],row["case"]]
            assert r["Hash"]==row["hash"] and r["Size"]==row["length"]
            assert r["Valid"]==(row["expected"] is not None)
    text=["# Bounded readers on whole input documents","",
          "[Controller](../cmd/readers/main.go) · [Examples](cases.py) · [First pass](measurements/read-1.jsonl) · "
          "[Second pass](measurements/read-2.jsonl)","",
          "The two passes used 192 documents. Each family has 48 valid documents and 48 invalid ones. "
          "Each method processed valid cases in five shuffled blocks. The second pass reversed the order of jobs and methods. "
          "Invalid cases ran once per method per pass and do not enter the rankings. All 12,480 valid reads and 2,496 rejections matched, "
          "including table order and signed values.","",
          "Each trial starts with an input byte slice in memory. The existing command accepts a reader and pays for an internal "
          "copy. The candidates take the bytes directly. This comparison includes the cost of those different interfaces. "
          "It excludes opening a file, process startup, computing the requested answer and result checks. "
          "A shorter read does not imply the same improvement in a whole command.","",
          "For each method, sum its 48 job medians. Divide the original total by the candidate total. "
          "A ratio above one favors the candidate. Ranking uses the first pass. Short includes documents no larger than "
          "256 bytes. These are development measurements on one Apple Silicon machine and do not change any shipped command.",""]
    for kind,label in (("step","Repeating updates"),("sum","Integer tables")):
        groups=[[r for r in rows.values() if r["Kind"]==kind and r["Valid"]] for rows in (a,b)]
        tiny=sum(r["Size"]<=256 for r in groups[0])
        text.extend([f"## {label}","",f"Each pass includes {tiny} short documents.","",
                     "| Method | First ms | First ratio | Wins | Second ms | Second ratio | Wins | Short wins first | Short wins second |",
                     "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        def stats(rows,k):
            total=sum(r["t"][k] for r in rows)
            base=sum(r["t"]["Base"] for r in rows)
            wins=[r for r in rows if r["t"][k]<r["t"]["Base"]]
            return total,base/total,len(wins),sum(r["Size"]<=256 for r in wins)
        for k in sorted(METHODS,key=lambda key:stats(groups[0],key)[0]):
            n,x,w,t=stats(groups[0],k)
            m,y,v,u=stats(groups[1],k)
            name=f"[{k}]({kind}/{k}/README.md)" if k!="Base" else "Original"
            text.append(f"| {name} | {n/1e6:.4f} | {x:.3f}× | {w} | {m/1e6:.4f} | {y:.3f}× | {v} | {t} | {u} |")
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
        assert result.encode()==(HERE/"RESULTS.md").read_bytes()
        print("Verified 14,976 input checks")
    else:
        print(result,end="")
