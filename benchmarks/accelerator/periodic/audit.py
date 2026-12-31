"""Verify the first-call repeated-update results from recorded timings."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirm
import screen
import model

M=HERE/"measurements"
TICKS=confirm.HORIZONS
TITLES={"new":"Reserved","applications":"Familiar"}


def read(turn,inputs=False):
    raw=(M/f"confirm-{turn}.jsonl").read_bytes().splitlines()
    assert len(raw)==193
    meta=json.loads(raw[0])
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert meta["turn"]==turn and meta["system"]=="Darwin" and meta["machine"]=="arm64"
    assert meta["selected"]=="BW" and meta["runner"]=="BO"
    assert meta["manifest"]==(HERE/"RESERVED.txt").read_text().strip()
    specs=list(confirm.specs())
    rows={}
    keys={}
    for i,line in zip(confirm.order(turn),raw[1:]):
        r=json.loads(line)
        assert r["id"]==i and i not in rows
        j=r["job"]
        spec=specs[i]
        assert tuple(j[k] for k in ("folder","name","ticks","seed"))==spec
        assert 1<=j["dimension"]<=16 and 1<=j["period"]<=16 and 0<=j["bits"]<=4096
        for k in ("state","answer"):
            assert len(bytes.fromhex(j[k]))==32 and len(j[k])==64
        key=j["folder"],j["name"]
        state=j["dimension"],j["period"],j["state"],j["seed"]
        assert keys.setdefault(key,state)==state
        assert r["sequence"]==confirm.plan(i,spec,turn)
        assert len(r["sequence"])==len(r["ns"])==7*len(confirm.methods(spec))
        assert all(type(t) is int and t>0 for t in r["ns"])
        r["t"]={k:median(t for m,t in zip(r["sequence"],r["ns"]) if k==m)
                for k in confirm.methods(spec)}
        if inputs:
            assert confirm.generate(spec)[2]==j,(i,j)
        rows[i]=r
    assert len(keys)==48 and sum(len(r["ns"]) for r in rows.values())==5712
    return meta,[rows[i] for i in range(192)]


def data(inputs):
    assert confirm.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    assert confirm.order(1)==confirm.order(2)[::-1]
    ranking=screen.rank(confirm.DEVELOP,inputs)
    assert [k[1] for k in ranking[:2]]==["BW","BO"]
    u,a=read(1,inputs)
    v,b=read(2)
    for x,y in zip(a,b):
        assert x["job"]==y["job"] and x["sequence"]==y["sequence"][::-1]
    return (u,v),(a,b),ranking


def choose(rows,folder="new",ticks=None):
    return [r for r in rows if r["job"]["folder"]==folder and
            (ticks is None or r["job"]["ticks"]==ticks)]


def stats(rows,k):
    times=[r["t"] for r in rows if k in r["t"]]
    ratios=[t[k]/t["A"] for t in times]
    wins=sum(x>1 for x in ratios)
    ties=ratios.count(1)
    a=sum(x["A"] for x in times)
    b=sum(x[k] for x in times)
    return b/a,wins,ties,len(times)-wins-ties,min(ratios),max(ratios),a,b


def passed(rows,k):
    rel,_,_,_,low,*_=stats(rows,k)
    return rel>=2 and low>=10/11


def label(n):
    return "10¹⁵" if n==10**15 else f"{n:,}"


def report(inputs=False):
    meta,both,ranking=data(inputs)
    def by_tick(t,k):
        return [stats(choose(rows,ticks=t),k) for rows in both]
    def ratios(t,k):
        return " and ".join(f"{r[0]:,.2f}×" for r in by_tick(t,k))
    def verdict(t,k):
        return "met" if all(passed(choose(rows,ticks=t),k) for rows in both) else "missed"
    def micro(t):
        return " and ".join(f"{r[6]/24000:.2f}" for r in by_tick(t,"M"))
    words="met" if all(verdict(n,"M")=="met" for n in TICKS) else "missed"
    lines=["# Repeated updates on a first call", "",
        "[Plan](README.md) · [Fixed choices](CHOICES.md) · [Audit](audit.py) · "
        "[Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)", "",
        f'At 200,000 ticks, the literal loops across 24 reserved workloads took {ratios(200000,"D")} '
        f'the total time of the selected solver. At 12 ticks those ratios were {ratios(12,"D")}. '
        f'The comparison with the dense matrix control across all four horizons {words} the predefined '
        'twofold test. A target requires at least twice the speed in total and no job more than 10% '
        'slower in either pass for the specified horizon.', "",
        f'At 10¹⁵ ticks the mean of 24 reserved job medians for A was {micro(10**15)} microseconds. '
        f'The dense matrix comparison gave {ratios(10**15,"M")}. No step-by-step time was measured at '
        'this horizon. A comparison against the second finalist is also included.', "",
        f'All 11,424 calls agreed on the full integer tuple. Each job used seven interleaved calls per '
        f'method with fresh local work. Inputs were in memory. This measures one calculation including '
        f'its own setup after imports, outside public input validation. CPython {meta[0]["python"]} and '
        f'{meta[1]["python"]} ran on one Apple Silicon Mac. The second pass reversed both orders and '
        'changed interpreter version.', "",
        "## Results by horizon", "",
        "A is the fixed BW solver. Rivals are the BO runner-up B, the general dense matrix reference M, "
        "each author’s direct update loop D and the code specialized for each familiar workload X. "
        "The checked public package adds growth and shape guards. These measurements apply to the "
        "research functions. Ratios divide the rival’s sum of job medians by the sum for A. A value "
        "above one favors A.", "",
        "| Pass | Set | Ticks | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(both,1):
        for folder in ("new","applications"):
            for ticks in TICKS:
                rs=choose(rows,folder,ticks)
                for k in "DMBX":
                    if k not in rs[0]["t"]:
                        continue
                    ratio,w,t,l,lo,hi,a,b=stats(rs,k)
                    lines.append(f"| {turn} | {TITLES[folder]} | {label(ticks)} | {k} | {a/1e6:.4f} | "
                                 f"{b/1e6:.4f} | {ratio:,.3f}× | {w} | {t} | {l} | {lo:,.3f}× | {hi:,.3f}× |")
    lines.extend(["","## The twofold rule on reserved programs",""])
    for t in TICKS:
        lines.append(f'* At {label(t)} ticks A {verdict(t,"M")} the target against M'
                     +(f' and {verdict(t,"D")} it against D.' if t<10**15 else '.'))
    lines.extend(["","## Development totals in milliseconds","",
        "The selection used three blocks of all 24 candidates on familiar applications with different seeds. "
        "Development calls are separate from the comparison above. Every method uses the same inputs at the four horizons.", "",
        "| Rank | Method | Total | 12 | 4,096 | 200,000 | 10¹⁵ |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: |"])
    for i,(total,k,vals) in enumerate(ranking,1):
        lines.append(f"| {i} | [{k}](python/{k}/README.md) | "+"".join(f"{v/1e6:.4f} | " for v in (total,*vals)).rstrip())
    for turn,rows in enumerate(both,1):
        lines.extend(["",f"## Pass {turn} medians in microseconds","",
            "The size column gives fields × steps per period. Bits is the largest bit length in the output. "
            "The application links explain the state and update. Specialist times link to the specialized method.", "",
            "| Set | Example | Ticks | Size | Bits | A | B | D | M | X |",
            "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for r in rows:
            j,ts=r["job"],r["t"]
            f,name=j["folder"],j["name"]
            def val(k):
                if k not in ts:
                    return "—"
                s=f"{ts[k]/1000:.3f}"
                return f"[{s}](specialists/{name}/README.md)" if k=="X" else s
            lines.append(f'| {TITLES[f]} | [{name}]({f}/{name}/README.md) | {label(j["ticks"])} | '
                         f'{j["dimension"]} × {j["period"]} | {j["bits"]} | '
                         +" | ".join(val(k) for k in "ABDMX")+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("verify","report"))
    p.add_argument("--inputs",action="store_true")
    opts=p.parse_args()
    result=report(opts.inputs)
    if opts.mode=="verify":
        assert (HERE/"RESULTS.md").read_bytes()==result.encode()
        print("Verified 6,912 development and 11,424 comparison calls.")
    else:
        print(result,end="")
