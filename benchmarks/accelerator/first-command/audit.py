"""Reproduce first-use statistics, the trial order and input commitments."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
M=HERE/"measurements"
sys.path.insert(0,str(HERE))
import launch as l


def read(turn,inputs=False):
    raw=(M/f"commands-{turn}.jsonl").read_bytes().splitlines()
    assert len(raw)==73
    meta=json.loads(raw[0])
    assert meta["version"]==l.VERSION and meta["revision"]==l.REVISION
    assert meta["turn"]==turn and meta["arch"]=="arm64" and meta["system"]=="Darwin"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert meta["fingerprint"]==l.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    assert set(meta["modules"])==set(l.MODULES)
    assert set(meta["files"])=={"combined",*l.FAMILIES}
    assert meta["files"]["combined"]==l.KEY
    for family,dir_name in zip(l.FAMILIES,l.SIBLINGS):
        with (HERE.parent/dir_name/"measurements"/"commands-1.jsonl").open("rb") as f:
            assert meta["files"][family]==json.loads(f.readline())["files"]["primary"]
    for k in ("modules","files"):
        assert all(len(bytes.fromhex(v))==32 for v in meta[k].values())
    specs=list(l.specs())
    rows={}
    for i,line in zip(l.order(turn),raw[1:]):
        r=json.loads(line)
        j=r["job"]
        assert i==j["id"] and i not in rows
        spec=specs[i]
        assert tuple(j[k] for k in ("family","name","scale","seed"))==spec
        assert j["length"]>0 and j["size"]
        assert all(len(bytes.fromhex(j[k]))==32 for k in ("data","result","formula"))
        if inputs:
            assert l.packed(l.inputs(i,spec)[0])==l.packed(j),spec
        assert r["sequence"]==l.sequence(i,turn)
        assert len(r["ns"])==len(r["sequence"])==20
        assert all(type(x) is int and x>0 for x in r["ns"])
        r["t"]={k:median(t for m,t in zip(r["sequence"],r["ns"]) if m==k) for k in "CSPD"}
        rows[i]=r
    assert len(rows)==72
    return meta,[rows[i] for i in range(72)]


def data(inputs=False):
    a,x=read(1,inputs)
    b,y=read(2)
    assert a["files"]==b["files"] and a["modules"]==b["modules"]
    assert l.order(1)==l.order(2)[::-1]
    for u,v in zip(x,y):
        assert u["job"]==v["job"] and u["sequence"]==v["sequence"][::-1]
    return (a,b),(x,y)


def subset(rows,label):
    return [r for r in rows if label in (r["job"]["family"],r["job"]["scale"],"all")]


def stats(rows,k):
    t=[r["t"] for r in rows]
    ratios=[v[k]/v["C"] for v in t]
    a,b=(sum(v[m] for v in t) for m in ("C",k))
    wins=sum(value>1 for value in ratios)
    ties=ratios.count(1)
    return b/a,wins,ties,len(ratios)-wins-ties,min(ratios),max(ratios),a,b


def passed(rows,k):
    ratio,w,t,lost,worst,*_=stats(rows,k)
    if k=="S":
        return ratio>=10/11
    return ratio>=2 and worst>=10/11


def report(inputs=False):
    meta,both=data(inputs)
    def ratio(k,tag="all"):
        return " and ".join(f"{stats(subset(rows,tag),k)[0]:.3f}×" for rows in both)
    def wins(k):
        return " and ".join(str(stats(rows,k)[1]) for rows in both)
    text=["# Four calculations in one executable","",
          "[Plan](DESIGN.md) · [Audit](audit.py) · [First pass](measurements/commands-1.jsonl) · "
          "[Reverse pass](measurements/commands-2.jsonl)","",
          f'Across 72 reserved jobs the installed Python accelerator took {ratio("P")} as long as '
          f'the combined program. The combined program won {wins("P")} of 72 comparisons. '
          f'Direct Python code took {ratio("D")} as long overall and {ratio("D","short")} as long on the short jobs.',"",
          f'The four standalone Go programs took {ratio("S")} as long as the combined binary on the same mix. '
          f'The combined program won {wins("S")} of 72 head-to-head tests. '
          'The same algorithms run on both sides of this comparison. Small differences can reflect launch noise.',"",
          f'All 2,880 process launches returned the expected bytes. The same Apple Silicon Mac ran both passes, '
          f'with CPython {meta[0]["python"]} and {meta[1]["python"]}. Each of the 24 previously unseen applications supplied '
          'three jobs. Each method ran once in each of five shuffled blocks. Pass two reversed the jobs and the methods. '
          'C is the combined command. S is the matching single-purpose command. P uses the installed portable '
          '[0.27.0 package](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0). D runs the literal application.',"",
          'The timer includes spawning a process, reading a prepared local file, doing the work, collecting output and exit. '
          'Builds, installation, generating inputs and checking results are separate. Files may be in the operating system cache. '
          'The Python comparisons include interpreter overhead. Nothing here establishes a speedup for arbitrary programs.',"",
          "## Prespecified targets","",
          "P and D each require a twofold advantage in total with no individual loss above 10% on either pass. "
          "S requires total C time within 10% of the separate commands or faster, on both passes. "
          "The breakdown shows the same checks for each family and size.","",
          "| Group | Jobs | P | D | S |","| --- | ---: | --- | --- | --- |"]
    keys=("all",*l.FAMILIES,*l.SCALES)
    for k in keys:
        groups=[subset(rows,k) for rows in both]
        yn=["Yes" if all(passed(g,m) for g in groups) else "No" for m in "PDS"]
        text.append(f"| {k} | {len(groups[0])} | "+" | ".join(yn)+" |")
    text.extend(["","## Timings","",
        "Divide the sum of the competing method’s medians by the sum for C on the same jobs. "
        "A ratio above one favors C. The low and high values are individual extremes. "
        "Times are sums in milliseconds. Family groups and size groups overlap.","",
        "| Pass | Group | Rival | C ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn,rows in enumerate(both,1):
        for tag in keys:
            for k in "PDS":
                r,w,t,lost,lo,hi,a,b=stats(subset(rows,tag),k)
                text.append(f"| {turn} | {tag} | {k} | {a/1e6:.3f} | {b/1e6:.3f} | {r:.3f}× | {w} | {t} | "
                            f"{lost} | {lo:.3f}× | {hi:.3f}× |")
    for turn,rows in enumerate(both,1):
        text.extend(["",f"## Pass {turn} job medians in milliseconds","",
            "| Command | Job | Size | Work | C | S | P | D |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"])
        for row in rows:
            j=row["job"]
            f,k=j["family"],j["name"]
            path=f"new/q{l.FAMILIES.index(f)+13}/{k}/README.md"
            values=[f'{row["t"][m]/1e6:.3f}' for m in "CSPD"]
            text.append(f'| {f} | [{k}]({path}) | {j["scale"]} | {j["size"]} | '+" | ".join(values)+" |")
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
        assert (HERE/"RESULTS.md").read_bytes()==result.encode()
        print("Verified 2,880 combined and standalone command launches")
    else:
        print(result,end="")
