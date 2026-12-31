"""Verify the first-call deterministic walk results from recorded timings."""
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
SCALES=confirm.SCALES
TITLES={"new":"Reserved","applications":"Familiar"}


def read(turn,inputs=False):
    raw=(M/f"confirm-{turn}.jsonl").read_bytes().splitlines()
    assert len(raw)==241
    meta=json.loads(raw[0])
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert meta["turn"]==turn and meta["system"]=="Darwin" and meta["machine"]=="arm64"
    assert meta["selected"]=="BY" and meta["runner"]=="BO"
    assert meta["manifest"]==(HERE/"RESERVED.txt").read_text().strip()
    specs=list(confirm.specs())
    rows={}
    keys={}
    for i,line in zip(confirm.order(turn),raw[1:]):
        r=json.loads(line)
        assert r["id"]==i and i not in rows
        j=r["job"]
        spec=specs[i]
        assert tuple(j[k] for k in ("folder","name","scale","seed"))==spec
        assert (j["n"],j["m"],j["horizon"])==SCALES[spec[2]]
        assert type(j["steps"]) is int and (j["horizon"]//2)*(j["m"]-1)+j["horizon"]<=j["steps"]<=j["m"]*j["horizon"]
        for k in ("problem","answer"):
            assert len(bytes.fromhex(j[k]))==32 and len(j[k])==64
        key=j["folder"],j["name"]
        state=j["seed"]
        assert keys.setdefault(key,state)==state
        assert r["sequence"]==confirm.plan(i,spec,turn)
        assert len(r["sequence"])==len(r["ns"])==5*len(confirm.methods(spec))
        assert all(type(t) is int and t>0 for t in r["ns"])
        r["t"]={k:median(t for m,t in zip(r["sequence"],r["ns"]) if k==m)
                for k in confirm.methods(spec)}
        if inputs:
            assert confirm.generate(spec)[2]==j,(i,j)
        rows[i]=r
    assert len(keys)==48 and sum(len(r["ns"]) for r in rows.values())==5880
    return meta,[rows[i] for i in range(240)]


def data(inputs):
    assert confirm.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    assert confirm.order(1)==confirm.order(2)[::-1]
    ranking=screen.rank(confirm.DEVELOP,inputs)
    assert [k[1] for k in ranking[:2]]==["BY","BO"]
    u,a=read(1,inputs)
    v,b=read(2)
    for x,y in zip(a,b):
        assert x["job"]==y["job"] and x["sequence"]==y["sequence"][::-1]
    return (u,v),(a,b),ranking


def choose(rows,folder="new",scale=None):
    return [r for r in rows if r["job"]["folder"]==folder and
            (scale is None or r["job"]["scale"]==scale)]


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
    return n.capitalize()


def report(inputs=False):
    meta,both,ranking=data(inputs)
    def by_scale(t,k):
        return [stats(choose(rows,scale=t),k) for rows in both]
    def ratios(t,k):
        return " and ".join(f"{r[0]:,.2f}×" for r in by_scale(t,k))
    def micro(t):
        return " and ".join(f"{r[6]/24000:.2f}" for r in by_scale(t,"M"))
    lines=["# Weighted walks with deterministic transitions", "",
        "[Design](README.md) · [Selection](CHOICES.md) · [Audit](audit.py) · "
        "[Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)", "",
        f'On the 24 reserved large jobs the direct loops took {ratios("large","D")} the total time '
        f'of the selected solver. For short jobs the ratios were {ratios("short","D")}. '
        f'Walking each orbit separately took {ratios("large","R")} as long on large jobs. '
        f'The other finalist took {ratios("large","B")} as long.', "",
        f'For a single walk of 10¹⁵ steps the mean of the 24 reserved job medians for A was '
        f'{micro("single")} microseconds. For 1,024 walks per job it was {micro("batch")} microseconds. '
        'The direct loops were omitted at these horizons. The lengths describe the requested walks, '
        'so these jobs provide no measured comparison with exhaustive traversal.', "",
        f'All 11,760 confirmation calls gave the exact answer. Each method ran five times per job in '
        f'interleaved blocks. The two passes used CPython {meta[0]["python"]} and {meta[1]["python"]} '
        'on one Apple Silicon Mac. Pass two reversed the job and method orders. Each measurement '
        'starts with a validated graph, costs and queries available in memory. It includes local '
        'setup but excludes importing modules, preparing and validating data and checking the answers.', "",
        "## Results by scale", "",
        "A is BY and B is BO. Both reuse paths within one batch. M doubles distances for the entire "
        "graph. R visits orbits separately for each query. D runs the application’s original "
        "step-by-step loop. X uses a shortcut for each "
        "familiar calculation. Divide each rival’s sum of medians by the sum for A. A ratio above "
        "one favors A. Each row compares 24 jobs.", "",
        "| Pass | Set | Scale | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(both,1):
        for folder in ("new","applications"):
            for scale in SCALES:
                rs=choose(rows,folder,scale)
                for k in "DRMBX":
                    if k not in rs[0]["t"]:
                        continue
                    ratio,w,t,l,lo,hi,a,b=stats(rs,k)
                    lines.append(f"| {turn} | {TITLES[folder]} | {label(scale)} | {k} | {a/1e6:.4f} | "
                                 f"{b/1e6:.4f} | {ratio:,.3f}× | {w} | {t} | {l} | {lo:,.3f}× | {hi:,.3f}× |")
    lines.extend(["","## The twofold rule","",
        "Require a ratio of at least two in each pass and no loss above 10% within the given group. "
        "The same rule applies to every rival. Each column reports whether A met that rule.", "",
        "| Set | Scale | D | R | M | B | X |","| --- | --- | --- | --- | --- | --- | --- |"])
    for folder in ("new","applications"):
        for t in SCALES:
            rs=[choose(rows,folder,t) for rows in both]
            verdicts=[]
            for k in "DRMBX":
                if k not in rs[0][0]["t"]:
                    verdicts.append("—")
                else:
                    verdicts.append("Yes" if all(passed(g,k) for g in rs) else "No")
            lines.append(f"| {TITLES[folder]} | {label(t)} | "+" | ".join(verdicts)+" |")
    lines.extend(["","## Development totals in milliseconds","",
        "The selection used three blocks of all 24 candidates on familiar applications with different seeds. "
        "Development calls are separate from the comparison above. Every method uses the same inputs at the four sizes.", "",
        "| Rank | Method | Total | Tiny | Single | Medium | Batch |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: |"])
    for i,(total,k,vals) in enumerate(ranking,1):
        lines.append(f"| {i} | [{k}](python/{k}/README.md) | "+"".join(f"{v/1e6:.4f} | " for v in (total,*vals)).rstrip())
    for turn,rows in enumerate(both,1):
        lines.extend(["",f"## Pass {turn} medians in microseconds","",
            "Size gives states × questions. Steps gives the sum of the requested lengths. "
            "The application links explain the calculation. Specialist times link to the specialized method.", "",
            "| Set | Example | Scale | Size | Steps | A | B | D | R | M | X |",
            "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for r in rows:
            j,ts=r["job"],r["t"]
            f,name=j["folder"],j["name"]
            def val(k):
                if k not in ts:
                    return "—"
                s=f"{ts[k]/1000:.3f}"
                return f"[{s}](specialists/{name}/README.md)" if k=="X" else s
            lines.append(f'| {TITLES[f]} | [{name}]({f}/{name}/README.md) | {label(j["scale"])} | '
                         f'{j["n"]:,} × {j["m"]:,} | {j["steps"]:,} | '
                         +" | ".join(val(k) for k in "ABDRMX")+" |")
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
        print("Verified 6,912 development and 11,760 comparison calls.")
    else:
        print(result,end="")
