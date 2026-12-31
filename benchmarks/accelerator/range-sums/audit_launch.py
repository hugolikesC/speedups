"""Check the timing schedule and summary for the public range solver."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit
import launch

M=HERE/"measurements"


def read(turn,inputs=False):
    lines=(M/f"launch-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==97
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["revision"]==launch.REVISION
    assert meta["version"]==launch.VERSION and meta["arch"]=="arm64" and meta["system"]=="Darwin"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert set(meta["modules"])=={"__init__","range_sum","_power_sums","_range_check","accelerator"}
    assert all(len(bytes.fromhex(x))==32 for x in meta["modules"].values())
    specs=list(launch.specs())
    work={}
    seen={}
    for i,line in zip(launch.order(turn),lines[1:]):
        r=json.loads(line)
        j=r["job"]
        assert i==r["id"] and i not in work
        spec=specs[i]
        assert tuple(j[n] for n in ("folder","name","scale","seed"))==spec
        assert 2<=j["d"]<=4 and type(j["points"]) is int and j["points"]>=0
        if spec[2] in launch.TARGETS:
            assert j["points"]>=launch.TARGETS[spec[2]]
        else:
            assert j["n"]==(4 if spec[2]=="short" else 10**12)
        assert j["length"]>0
        assert all(len(bytes.fromhex(j[k]))==32 for k in ("formula","payload","answer"))
        key=j["folder"],j["name"]
        value=j["d"],j["formula"]
        assert seen.setdefault(key,value)==value
        assert r["sequence"]==launch.plan(i,spec,turn)
        assert len(r["ns"])==5*len(launch.modes(spec))==len(r["sequence"])
        assert all(type(t) is int and t>0 for t in r["ns"])
        r["t"]={k:median(t for code,t in zip(r["sequence"],r["ns"]) if code==k)
                for k in launch.modes(spec)}
        if inputs:
            assert launch.make(spec)[0]==j,i
        work[i]=r
    assert len(seen)==24 and sum(len(r["ns"]) for r in work.values())==1800
    return meta,[work[i] for i in range(96)]


def data(inputs=False):
    a,x=read(1,inputs)
    b,y=read(2)
    assert a["modules"]==b["modules"] and launch.order(1)==launch.order(2)[::-1]
    for one,two in zip(x,y):
        assert one["job"]==two["job"] and one["sequence"]==two["sequence"][::-1]
    return (a,b),(x,y)


def report(inputs=False):
    meta,both=data(inputs)
    def group(rows,t):
        return [r for r in rows if r["job"]["scale"]==t]
    def rel(t,k):
        return " and ".join(f"{audit.stats(group(rows,t),k)[0]:.3f}×" for rows in both)
    def wins(t,k):
        return " and ".join(str(audit.stats(group(rows,t),k)[1]) for rows in both)
    def mean(t):
        return " and ".join(f"{audit.stats(group(rows,t),'M')[6]/24e6:.2f}" for rows in both)
    text=["# One nested range sum in a fresh Python process", "",
        "[Design](COMMANDS.md) · [Code](launch.py) · [Audit](audit_launch.py) · "
        "[First pass](measurements/launch-1.jsonl) · [Second pass](measurements/launch-2.jsonl)", "",
        f'At 2.5 million or more terms the ordinary generator expressions took {rel("large","D")} '
        f'the total time of the installed range solver, which won {wins("large","D")} of the '
        f'24 comparisons. At the 25,000-term threshold the corresponding ratios were '
        f'{rel("middle","D")}. At outer size four they were {rel("short","D")}.', "",
        f'With an outer size of one trillion, the average job median for A was {mean("trillion")} ms. '
        f'The problem-specific shortcuts took {rel("trillion","X")} as long in total. We did not run '
        'exhaustive loops at this size.', "",
        f'All 3,600 processes returned the exact expected integer. CPython {meta[0]["python"]} and '
        f'{meta[1]["python"]} used the same [portable 0.26.0 release]'
        '(https://github.com/hugolikesC/speedups/releases/tag/v0.26.0) on one Apple Silicon Mac. '
        'The probe runs a single command per answer from just before process creation until exit and '
        'output capture. This includes imports, loading the example and its prepared parameters, '
        'parsing the formula and validation where needed, and printing the answer. Installation, '
        'preparing the file and checking the result are separate. The operating system can keep '
        'files and interpreter bytecode warm. Pass two reversed both orders.', "",
        "## Sums of medians", "",
        "A calls the standard solver. D runs a direct Python generator, M uses the general rational "
        "calculation and X is a formula derived by hand for the given application. These are the "
        "same 24 tasks at four scales, with five launches per method per task in each pass. Each ratio "
        "divides the rival time by A. A value above one favors A.", "",
        "| Pass | Scale | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(both,1):
        for scale in launch.SIZES:
            jobs=group(rows,scale)
            assert len(jobs)==24
            for k in "DMX":
                if k not in jobs[0]["t"]:
                    continue
                ratio,w,t,l,lo,hi,a,b=audit.stats(jobs,k)
                text.append(f"| {turn} | {scale} | {k} | {a/1e6:.2f} | {b/1e6:.2f} | {ratio:.3f}× | "
                            f"{w} | {t} | {l} | {lo:.3f}× | {hi:.3f}× |")
    text.extend(["","## Predefined targets","",
        "At each scale, require twice the speed in total and no individual loss over 10% in either pass. "
        "A dash means the comparison was omitted.", "",
        "| Scale | Against D | Against M | Against X |","| --- | --- | --- | --- |"])
    for scale in launch.SIZES:
        cols=[]
        for k in "DMX":
            if k not in group(both[0],scale)[0]["t"]:
                cols.append("—")
            else:
                cols.append("Yes" if all(audit.passed(group(rows,scale),k) for rows in both) else "No")
        text.append(f"| {scale} | "+" | ".join(cols)+" |")
    for turn,rows in enumerate(both,1):
        text.extend(["",f"## Pass {turn} job medians in milliseconds","",
            "The terms column counts index combinations. It is independent of the measured time.", "",
            "| Problem | Scale | Loops | Outer size | Terms | A | D | M | X |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for row in rows:
            j,ts=row["job"],row["t"]
            k=j["name"]
            values=[f"{ts[c]/1e6:.3f}" if c in ts else "—" for c in "ADMX"]
            text.append(f'| [{k}](loop/{k}/README.md) | {j["scale"]} | {j["d"]} | '
                        f'{j["n"]:,} | {j["points"]:,} | '+" | ".join(values)+" |")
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
        assert (HERE/"LAUNCH.md").read_bytes()==result.encode()
        print("Verified 3,600 installed commands including launch and exit.")
    else:
        print(result,end="")
