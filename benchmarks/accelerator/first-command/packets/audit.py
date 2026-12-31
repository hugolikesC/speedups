"""Rebuild the paired batch results and check process counts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
M=HERE/"measurements"
sys.path.insert(0,str(HERE))
import measure as trial


def read(turn,inputs=False):
    lines=(M/f"commands-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==73
    meta=json.loads(lines[0])
    assert meta["turn"]==turn
    run=meta["runtime"]
    assert run["arch"]=="arm64" and run["system"]=="Darwin"
    assert run["python"].startswith("3.13." if turn==1 else "3.15.")
    assert run["version"]==trial.single.VERSION
    assert set(run["modules"])==set(trial.single.MODULES)
    assert all(len(bytes.fromhex(h))==32 for h in run["modules"].values())
    assert meta["files"]==dict(packet=trial.PACKET,first=trial.single.KEY)
    assert meta["fingerprint"]==trial.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    assert meta["specialists"]==trial.manifest("specialists")
    specs=list(trial.specs())
    work={}
    processes=0
    for i,line in zip(trial.order(turn),lines[1:]):
        r=json.loads(line)
        j=r["job"]
        assert j["id"]==i and i not in work
        assert (j["name"],j["count"],j["seed"])==specs[i]
        assert len(j["kinds"])==j["count"] and set(j["kinds"])<=set(trial.single.FAMILIES)
        assert 0<j["length"]<=32*1024**2
        for t in range(j["count"]-7):
            assert set(j["kinds"][t:t+8])==set(trial.single.FAMILIES)
        assert all(len(bytes.fromhex(j[k]))==32 for k in ("data","result"))
        if inputs:
            assert j==trial.prepare(i,specs[i])[0]
        seq=r["sequence"]
        assert seq==trial.sequence(i,turn) and len(seq)==len(r["ns"])==25
        assert all(type(ns) is int and ns>0 for ns in r["ns"])
        r["t"]={k:median(t for m,t in zip(seq,r["ns"]) if k==m) for k in trial.METHODS}
        processes+=sum(j["count"] if k=="S" else 1 for k in seq)
        work[i]=r
    assert len(work)==72 and processes==6360
    return meta,[work[i] for i in range(72)]


def data(inputs):
    a,x=read(1,inputs)
    b,y=read(2)
    assert a["runtime"]["modules"]==b["runtime"]["modules"]
    assert trial.order(1)==trial.order(2)[::-1]
    for first,last in zip(x,y):
        assert first["job"]==last["job"] and first["sequence"]==last["sequence"][::-1]
    return (a,b),(x,y)


def stats(rows,n,k):
    ts=[r["t"] for r in rows if r["job"]["count"]==n]
    assert len(ts)==24
    ratios=[r[k]/r["B"] for r in ts]
    wins=sum(v>1 for v in ratios)
    ties=ratios.count(1)
    a,b=(sum(t[key] for t in ts) for key in ("B",k))
    return b/a,wins,ties,len(ts)-wins-ties,min(ratios),max(ratios),a,b


def passed(rows,n,k):
    times=[r["t"] for r in rows if r["job"]["count"]==n]
    batch=sum(v["B"] for v in times)
    other=sum(v[k] for v in times)
    if k!="S":
        return other>=2*batch and all(11*v[k]>=10*v["B"] for v in times)
    if n==1:
        return 11*other>=10*batch
    return 2*other>=n*batch and all(v[k]>=v["B"] for v in times)


def report(inputs=False):
    meta,both=data(inputs)
    def ratio(n,k):
        return " and ".join(f"{stats(rows,n,k)[0]:.3f}×" for rows in both)
    def ms(n,k):
        return " and ".join(f"{stats(rows,n,k)[7]/24e6:.3f}" for rows in both)
    lines=["# Batching different calculations in a single launch","",
           "[Design](DESIGN.md) · [Audit](audit.py) · [First pass](measurements/commands-1.jsonl) · "
           "[Reverse pass](measurements/commands-2.jsonl)","",
           f'Thirty-two individual Go commands took {ratio(32,"S")} as long as one packet in the two passes. '
           f'The mean of job medians fell from {ms(32,"S")} ms to {ms(32,"B")} ms. '
           f'For eight requests the ratios were {ratio(8,"S")}. For a single request they were {ratio(1,"S")}. '
           "These are startup savings on small calculations that were already available together. "
           "A computation did not become thirty times faster inside the process.","",
           f'The installed Python accelerator running all 32 in one fresh process took {ratio(32,"P")} as long as the batch program. '
           f'Tailored Python implementations using one process took {ratio(32,"X")} as long. '
           "All 3,600 timed batches matched the full sequence of expected outputs. They used 12,720 fresh processes, "
           "including 9,840 individual Go invocations.","",
           "## What was measured","",
           "B runs one Go packet. S starts the individual Go program once per request, serially, on separate prepared files. "
           "P uses the installed 0.27.0 wheel. D uses direct Python code. X is an independently written Python solution "
           "for the application. All three Python methods run the entire batch in one process and read the same file as B. "
           "D and X already know the formulas.","",
           f'Both passes used the same Apple Silicon Mac and binaries. The Python versions were '
           f'{meta[0]["runtime"]["python"]} and {meta[1]["runtime"]["python"]}. Each of 24 reserved applications '
           "ran at three sizes with five shuffled blocks. The second pass reversed the job and method orders. "
           "Timing includes process startup, reading prepared files, computing, capturing output and exit. "
           "Generation, creating the files, software installation and parent-side result checks are separate. "
           "Files may be cached. These runs exclude waiting for a batch to fill.","",
           "## Targets","",
           "S must take at least four times as long at eight requests and sixteen times at 32 with no individual losses. "
           "For one request B must stay within 10% of S in total or be faster. Against P, D and X require a twofold "
           "advantage and no loss over 10%. Both passes must qualify.","",
           "| Requests | S | P | D | X |","| ---: | --- | --- | --- | --- |"]
    for n in trial.COUNTS:
        yn=["Yes" if all(passed(rows,n,k) for rows in both) else "No" for k in "SPDX"]
        lines.append(f"| {n} | "+" | ".join(yn)+" |")
    lines.extend(["","## Per-size results","",
           "Divide the sum of rival medians by the sum of B medians for the same jobs. A ratio above one favors B. "
           "Low and high are the individual extremes. Each row contains 24 applications.","",
           "| Pass | Requests | Rival | B ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |",
           "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn,rows in enumerate(both,1):
        for n in trial.COUNTS:
            for k in "SPDX":
                ratio,w,t,lost,low,high,a,b=stats(rows,n,k)
                lines.append(f"| {turn} | {n} | {k} | {a/1e6:.3f} | {b/1e6:.3f} | {ratio:.3f}× | "
                             f"{w} | {t} | {lost} | {low:.3f}× | {high:.3f}× |")
    for turn,rows in enumerate(both,1):
        lines.extend(["",f"## Pass {turn} medians in milliseconds","",
                      "| App | Requests | Bytes | B | S | P | D | X |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for row in rows:
            name=row["job"]["name"]
            values=[f'{row["t"][k]/1e6:.3f}' for k in "BSPDX"]
            values[-1]=f"[{values[-1]}](specialists/{name}/README.md)"
            lines.append(f'| [{name}](new/{name}/README.md) | {row["job"]["count"]} | {row["job"]["length"]} | '
                         +" | ".join(values)+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("verify","report"))
    p.add_argument("--inputs",action="store_true")
    args=p.parse_args()
    value=report(args.inputs)
    if args.mode=="verify":
        assert value.encode()==(HERE/"RESULTS.md").read_bytes()
        print("Verified 3,600 batch observations and 12,720 processes")
    else:
        print(value,end="")
