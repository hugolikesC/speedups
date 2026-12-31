"""Check both calculation and reader trials, then render their results."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import launch as lab


def read(turn,inputs=False):
    lines=(HERE/"measurements"/f"commands-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==97
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["revision"]==lab.REVISION
    assert meta["system"]=="Darwin" and meta["machine"]=="arm64"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert meta["manifest"]==lab.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    specs=list(lab.specs())
    rows={}
    for i,line in zip(lab.order(turn),lines[1:]):
        row=json.loads(line)
        assert i==row["id"] and i not in rows
        j=row["job"]
        spec=specs[i]
        assert (j["name"],j["n"],j["seed"])==spec
        assert 0<j["size"]<=1024 and all(len(bytes.fromhex(j[k]))==32 for k in ("input","tree","answer"))
        if inputs:
            assert lab.inputs(spec)[0]==j
        for order,ns,keys,blocks,target in (("order","ns",lab.methods(j["n"]),5,"time"),
                                           ("readers","read_ns",lab.READERS,3,"parse")):
            assert row[order]==lab.sequence(i,keys,blocks,turn) and len(row[ns])==blocks*len(keys)
            assert all(type(v) is int and v>0 for v in row[ns])
            row[target]={k:median(t for m,t in zip(row[order],row[ns]) if m==k) for k in keys}
        rows[i]=row
    assert sum(len(r["ns"]) for r in rows.values())==2280
    assert sum(len(r["read_ns"]) for r in rows.values())==3744
    return meta,[rows[i] for i in range(96)]


def stats(rows,n,k,reading=False):
    g=[r["parse" if reading else "time"] for r in rows if n is None or r["job"]["n"]==n]
    base="Public" if reading else "A"
    ratios=[row[k]/row[base] for row in g]
    a=sum(row[base] for row in g)
    b=sum(row[k] for row in g)
    wins=sum(v>1 for v in ratios)
    ties=ratios.count(1)
    return b/a,wins,ties,len(g)-wins-ties,min(ratios),max(ratios),a,b


def report(inputs=False):
    first,x=read(1,inputs)
    second,y=read(2)
    assert lab.order(1)==lab.order(2)[::-1]
    for a,b in zip(x,y):
        assert a["job"]==b["job"]
        assert a["order"]==b["order"][::-1] and a["readers"]==b["readers"][::-1]
    if inputs:
        lab.check()
    both=(x,y)
    def ratio(n,k):
        return " and ".join(f"{stats(rows,n,k)[0]:,.3f}×" for rows in both)
    def mean(n,k):
        return " and ".join(f"{stats(rows,n,k)[7]/24000:.2f}" for rows in both)
    lines=["# Conditional totals including input checks","",
           "[Design](README.md) · [Reconstruction](audit.py) · [First pass](measurements/commands-1.jsonl) · "
           "[Reverse pass](measurements/commands-2.jsonl)","",
           f'Across 24 reserved formulas the ordinary Python loops took {ratio(200000,"D")} as long as the full checked '
           f'method at 200,000 positions and {ratio(8,"D")} as long at eight. At 200,000 the tailored solvers took '
           f'{ratio(200000,"X")} as long. A solver written for one formula can avoid reading a formula each time.',"",
           f'The mean of job medians for the public method at 200,000 positions was {mean(200000,"A")} microseconds. '
           f'The prebuilt expression form took {mean(200000,"T")} microseconds. At 10¹⁵ positions the complete method '
           f'took {mean(10**15,"A")} microseconds. No literal timing was attempted there.',"",
           f'All 4,560 calculations and 7,488 separate reads matched. One Apple Silicon Mac ran CPython '
           f'{first["python"]} and {second["python"]}. The second pass reversed job order and each method order. '
           "The clock starts with a source string and dictionary in memory for A and M. It includes reading, checking, "
           "a fresh engine and exact arithmetic. Imports, generating examples and verifying results are separate.","",
           "## Calculations","",
           "A uses the public conditional sum. M uses its checked reader and an independent finite-difference method. "
           "T receives a tree and still validates it. D is the direct expression. X is the specialist. Each row compares "
           "24 five-run medians. A ratio greater than one favors A. The final column checks a twofold total gain and no "
           "individual loss above 10% on both passes.","",
           "| Pass | Positions | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High | Both pass |",
           "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for turn,rows in enumerate(both,1):
        for n in lab.SIZES:
            for k in lab.methods(n)[1:]:
                r,w,t,l,lo,hi,a,b=stats(rows,n,k)
                yes=all(stats(seq,n,k)[0]>=2 and stats(seq,n,k)[4]>=10/11 for seq in both)
                lines.append(f"| {turn} | {n:,} | {k} | {a/1e6:.3f} | {b/1e6:.3f} | {r:,.3f}× | "
                             f"{w} | {t} | {l} | {lo:.3f}× | {hi:,.3f}× | {'Yes' if yes else 'No'} |")
    lines.extend(["","## Reading only","",
           "The twelve experimental readers assume valid expressions. They have no obligation to check malformed "
           "input. Their results measure a different contract. The ratio divides the sum of each reader’s three-run "
           "medians by that for the public reader. Each row covers 96 jobs.","",
           "| Pass | Reader | Public ms | Reader ms | Ratio | Public wins | Ties | Losses |",
           "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn,rows in enumerate(both,1):
        for k in lab.READERS[1:]:
            r,w,t,l,lo,hi,a,b=stats(rows,None,k,True)
            lines.append(f"| {turn} | [{k}](readers/{k}/README.md) | {a/1e6:.4f} | {b/1e6:.4f} | {r:.3f}× | {w} | {t} | {l} |")
    for turn,rows in enumerate(both,1):
        lines.extend(["",f"## Pass {turn} job medians in microseconds","",
             "| Formula | Positions | Bytes | A | T | M | D | X |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for row in rows:
            j=row["job"]
            name=j["name"]
            values=[f'{row["time"][k]/1000:.3f}' if k in row["time"] else "—" for k in "ATMDX"]
            values[-1]=f"[{values[-1]}](specialists/{name}/README.md)"
            lines.append(f'| [{name}](new/{name}/README.md) | {j["n"]:,} | {j["size"]} | '+" | ".join(values)+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("report","verify"))
    p.add_argument("--inputs",action="store_true")
    opts=p.parse_args()
    if opts.inputs and opts.mode!="verify":
        p.error("use --inputs with verify")
    output=report(opts.inputs)
    if opts.mode=="verify":
        assert output.encode()==(HERE/"RESULTS.md").read_bytes()
        print("Verified 4,560 calculations and 7,488 reads")
    else:
        print(output,end="")
