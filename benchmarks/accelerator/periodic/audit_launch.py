"""Check the timing schedule and summary for the public repeated updates."""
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
    lines=(M/f"shift-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==193
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["revision"]==launch.REVISION
    assert meta["version"]==launch.VERSION and meta["arch"]=="arm64" and meta["system"]=="Darwin"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert set(meta["modules"])=={"__init__","periodic","accelerator"}
    assert all(len(bytes.fromhex(x))==32 for x in meta["modules"].values())
    specs=list(launch.specs())
    work={}
    seen={}
    for i,line in zip(launch.order(turn),lines[1:]):
        r=json.loads(line)
        j=r["job"]
        assert i==r["id"] and i not in work
        spec=specs[i]
        assert tuple(j[n] for n in ("folder","name","ticks","seed"))==spec
        assert 1<=j["period"]<=16 and 1<=j["d"]<=16
        assert j["length"]>0
        assert all(len(bytes.fromhex(j[k]))==32 for k in ("state","payload","answer"))
        key=j["folder"],j["name"]
        value=j["d"],j["period"],j["state"]
        assert seen.setdefault(key,value)==value
        assert r["sequence"]==launch.plan(i,spec,turn)
        assert len(r["ns"])==5*len(launch.modes(spec))==len(r["sequence"])
        assert all(type(t) is int and t>0 for t in r["ns"])
        r["t"]={k:median(t for code,t in zip(r["sequence"],r["ns"]) if code==k)
                for k in launch.modes(spec)}
        if inputs:
            assert launch.make(spec)[0]==j,i
        work[i]=r
    assert len(seen)==48 and sum(len(r["ns"]) for r in work.values())==3120
    return meta,[work[i] for i in range(192)]


def data(inputs=False):
    a,x=read(1,inputs)
    b,y=read(2)
    assert a["modules"]==b["modules"] and launch.order(1)==launch.order(2)[::-1]
    for one,two in zip(x,y):
        assert one["job"]==two["job"] and one["sequence"]==two["sequence"][::-1]
    return (a,b),(x,y)


def report(inputs=False):
    meta,both=data(inputs)
    names=dict(new="Previously reserved",applications="Familiar")
    def pair(ticks,rival):
        return " and ".join(f"{audit.stats(audit.choose(rows,ticks=ticks),rival)[0]:.3f}×" for rows in both)
    def wins(ticks,rival):
        return " and ".join(str(audit.stats(audit.choose(rows,ticks=ticks),rival)[1]) for rows in both)
    text=["# One public update command including Python startup","",
         "[Design](COMMANDS.md) · [In-memory call](RESULTS.md) · [Audit](audit_launch.py) · "
         "[Pass one](measurements/shift-1.jsonl) · [Pass two](measurements/shift-2.jsonl)","",
         f'At two million updates the literal commands took {pair(2000000,"D")} the time of the '
         f'installed command for 24 previously reserved workloads with new seeds. The public method '
         f'won {wins(2000000,"D")} of the 24 comparisons. At 200,000 updates the corresponding '
         f'ratios were {pair(200000,"D")}, and at twelve updates they were {pair(12,"D")}. '
         'These measurements illustrate how the cost of starting a fresh process changes the answer.',"",
         f'All 6,240 commands returned the expected state and exited without errors. Each ran one '
         f'calculation using the [0.25.0 environment](https://github.com/hugolikesC/speedups/releases/tag/v0.25.0). '
         f'Pass one ran on CPython {meta[0]["python"]} and pass two on {meta[1]["python"]} on one Apple '
         'Silicon Mac, with the entire job and command order reversed. Each median uses five launches. '
         'The input is a prepared JSON file. The timer includes imports, making tuples, public validation, '
         'calculation, writing the result and process exit. Preparation, installation and checking the '
         'reply are excluded. The operating system may retain file pages and bytecode.',"",
         "A uses the installed checked accelerator. D runs the corresponding direct loop. M uses the "
         "dense matrix strategy in the same package. X is the application-specific shortcut on familiar "
         "workloads. We did not time a literal loop at a quadrillion ticks. These are new inputs to "
         "previously studied problems, on the same hardware.", "",
         "## Sums of job medians","",
         "Each row compares A with one rival for 24 jobs. A ratio above one favors A. The last column "
         "requires the twofold target in both passes with no individual loss over ten percent. "
         "The per-job ratios can reveal a cost hidden by the sums.", "",
         "| Pass | Workloads | Ticks | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max | Both pass |",
         "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for turn,rows in enumerate(both,1):
        for f in ("new","applications"):
            for ticks in launch.SIZES:
                rs=audit.choose(rows,f,ticks)
                for k in "DMX":
                    if k not in rs[0]["t"]:
                        continue
                    rel,w,t,l,lo,hi,ns,comp=audit.stats(rs,k)
                    passed=all(audit.passed(audit.choose(v,f,ticks),k) for v in both)
                    text.append(f'| {turn} | {names[f]} | {audit.label(ticks)} | {k} | {ns/1e6:.3f} | '
                                f'{comp/1e6:.3f} | {rel:.3f}× | {w} | {t} | {l} | {lo:.3f}× | '
                                f'{hi:.3f}× | {"yes" if passed else "no"} |')
    text.extend(["","## Installed sources","",
        "Both environments reported the same source fingerprints. The verifier checks matching metadata "
        "and reproduces the comparisons from the stored records.",""])
    for name,h in sorted(meta[0]["modules"].items()):
        text.append(f"* `{name}.py` has SHA-256 `{h}`.")
    for turn,rows in enumerate(both,1):
        text.extend(["",f"## Pass {turn} per-job medians in milliseconds","",
            "| Set | Example | Ticks | Fields × period | A | D | M | X |",
            "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |"])
        for row in rows:
            j,ts=row["job"],row["t"]
            folder,k=j["folder"],j["name"]
            values=[f"{ts[c]/1e6:.3f}" if c in ts else "—" for c in "ADMX"]
            text.append(f'| {names[folder]} | [{k}]({folder}/{k}/README.md) | {audit.label(j["ticks"])} | '
                        f'{j["d"]} × {j["period"]} | '+" | ".join(values)+" |")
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
        print("Verified 6,240 installed commands including launch and exit.")
    else:
        print(result,end="")
