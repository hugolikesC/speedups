"""Reconstruct first-launch comparisons from the two ordered observation files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_jobs as m

GROUPS = (("H",m.NEW), ("G",m.DEV), ("G+H",m.ALL))
PAIRS = ("installed","best","plain","source","checked","fast","build")


def serial(data):
    return json.dumps(data,separators=(",",":"))


def checked(root, replay, executable=None):
    jobs, work, receipts, platform = {}, {}, [], None
    names = set(f.name for f in root.glob("*.jsonl"))
    assert names=={"pass-1.jsonl","pass-2.jsonl"}
    h=m.sources()
    assert sha256((m.HERE/"unseen.sha256").read_bytes()).hexdigest() in (
        m.HERE/"PLAN.md").read_text()
    for t in (1,2):
        file=root/f"pass-{t}.jsonl"
        raw=file.read_bytes()
        receipts.append(f"{sha256(raw).hexdigest()}  measurements/{file.name}\n")
        stream=iter(raw.decode("ascii").splitlines())
        line=next(stream)
        head=json.loads(line)
        if platform is None:
            platform={k:head[k] for k in ("python","cc","rust","system","os","cpu","binaries")}
            lib="libstepfast."+("dylib" if head["system"]=="Darwin" else "so")
            assert list(platform["binaries"])==[lib,"stepfast_native.abi3.so","looprun","bytecode"]
            assert all(len(bytes.fromhex(x))==32 for x in platform["binaries"].values())
        assert line==serial(dict(turn=t,**platform,sources=h))
        for k in (m.ALL if t==1 else m.ALL[::-1]):
            src=m.c.translate(m.program(k).read_text(encoding="ascii")).encode("ascii")
            assert next(stream)==serial([k,sha256(src).hexdigest()])
        for k,n,seed,order in m.plan(t):
            line=next(stream)
            row=json.loads(line)
            answer=(m.reference(k,n,seed) if replay else
                    m.result(tuple(row[3]) if type(row[3]) is list else row[3]))
            parts,times=row[4],row[-1]
            assert line==serial([k,n,seed,answer,parts,order,times])
            assert len(parts)==5 and all(type(x) is int and x>=0 for x in parts)
            assert sum(parts[:4])==n and parts[4]<=32
            if executable:
                assert m.diagnostic(executable,k,n,seed,answer)==parts
            assert len(times)==len(order)==24
            values={key:[] for key in (*m.METHODS, "translate","cc","execute")}
            for method,(outer,splits) in zip(order,times):
                assert type(outer) is int and outer>0
                values[method].append(outer)
                if method=="build":
                    assert len(splits)==3 and sum(splits)==outer
                    for key,duration in zip(("translate","cc","execute"),splits):
                        assert type(duration) is int and duration>0
                        values[key].append(duration)
                elif method in m.previous.METHODS:
                    setup,call=splits
                    assert type(setup) is int and type(call) is int and 0<call<=call+setup<=outer
                    assert setup==0 if method in m.previous.METHODS[:2] else setup>0
                else:
                    assert splits is None
            assert all(len(seq)==3 for seq in values.values())
            medians={key:median(samples) for key,samples in values.items()}
            medians["best"]=min(medians["plain"],medians["expert"])
            assert (t,k,n) not in jobs
            jobs[t,k,n]=medians
            work[t,k,n]=parts
        assert next(stream,None) is None
    assert len(jobs)==len(work)==96
    return jobs,work,platform,"".join(receipts)


def render(jobs,work,platform):
    out=["# LoopRun from launch through exit","",
         "Generated from [all 2,304 launches](measurements) using [the fixed plan](PLAN.md). "
         "Every method is timed from outside the answering process. Times are means of "
         "the medians of three requests per job, in milliseconds. For the one-time C build, "
         "the outer time includes translation, writing the file, compiling and running it.","",
         f"CPython {platform['python']}, {platform['cc']}, {platform['rust']}, "
         f"{platform['system']} {platform['os']} {platform['cpu']}.",""]
    for name,digest in platform["binaries"].items():
        out.append(f"- {name} `{digest}`")
    out.extend(["","## Time per complete request","",
                "Best uses the faster of the ordinary loop and the independent Python solution, "
                "chosen for each file and input. Installed and source both use the prior translator. "
                "Installed gives it prepared bytecode. The C columns labeled checked and fast "
                "have a separate executable per rule already installed.","",
                "| Set | Iterations | Pass | Plain | Expert | Best | Source | Installed | LoopRun | Checked | Fast | Build C |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for tag,keys in GROUPS:
        for n in m.SIZES[::-1]:
            for t in (1,2):
                columns=("plain","expert","best","source","installed","looprun","checked","fast","build")
                cells=[sum(jobs[t,k,n][a] for k in keys)/len(keys)/1e6 for a in columns]
                out.append(f"| {tag} | {n:,} | {t} | "+" | ".join(f"{v:.6f}" for v in cells)+" |")
    out.extend(["","## Control time divided by LoopRun time","",
                "Above one favors LoopRun. Ratios divide the sums of the per-file medians. "
                "Repeated wins require the same file to clear the threshold on both passes. "
                "Worst is the largest LoopRun time divided by control time for a single file and pass.","",
                "| Set | Iterations | Control | Ratio 1 | Ratio 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |",
                "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
    for tag,keys in GROUPS:
        for n in m.SIZES[::-1]:
            for name in PAIRS:
                def total(t,a):
                    return sum(jobs[t,k,n][a] for k in keys)
                scores={(t,k):jobs[t,k,n][name]/jobs[t,k,n]["looprun"] for t in (1,2) for k in keys}
                minima=[min(scores[t,k] for t in (1,2)) for k in keys]
                ratios=" | ".join(f"{total(t,name)/total(t,'looprun'):.5f}" for t in (1,2))
                per=" | ".join(str(sum(scores[t,k]>1 for k in keys)) for t in (1,2))
                counts=" | ".join(str(sum(x>b for x in minima)) for b in (1,2,10))
                loss,t,k=max((1/s,t,k) for (t,k),s in scores.items())
                out.append(f"| {tag} | {n:,} | {name} | {ratios} | {per} | {counts} | {k} pass {t} {loss:.5g}× |")
    out.extend(["","## What a single C build cost","",
                "The three phase durations have independent medians. The whole time uses "
                "the median of the measured total and may differ from their sum. All times in milliseconds.","",
                "| Set | Iterations | Pass | Translate and save | Compile | Execute | Whole |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for tag,keys in GROUPS:
        for n in m.SIZES[::-1]:
            for t in (1,2):
                cells=[sum(jobs[t,k,n][a] for k in keys)/len(keys)/1e6
                       for a in ("translate","cc","execute","build")]
                out.append(f"| {tag} | {n:,} | {t} | "+" | ".join(f"{v:.6f}" for v in cells)+" |")
    out.extend(["","## All programs","",
                "Skipped counts combine polynomial and cycle advances. Each ratio is the "
                "smaller of both passes. The measured command prints just the final answer. "
                "The counts come from a separate invocation with diagnostics.","",
                "| File | Iterations | Skipped 1 | Skipped 2 | Installed | Better Python | Prebuilt fast C | Fresh C |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for k in m.NEW+m.DEV:
        path="unseen" if k in m.NEW else "../applications"
        for n in m.SIZES[::-1]:
            skips=[sum(work[t,k,n][1:3]) for t in (1,2)]
            ratios=[min(jobs[t,k,n][a]/jobs[t,k,n]["looprun"] for t in (1,2))
                    for a in ("installed","best","fast","build")]
            out.append(f"| [{k}]({path}/{k}.py) | {n:,} | {skips[0]:,} | {skips[1]:,} | "+
                       " | ".join(f"{s:.6g}" for s in ratios)+" |")
    return "\n".join(out)+"\n"


def check(root,mode,exe):
    jobs,work,meta,pins=checked(root/"measurements",mode!="tables",exe)
    tables=render(jobs,work,meta)
    if root!=HERE:
        tables=tables.replace("](PLAN.md)","](../PLAN.md)").replace("](../applications/","](../../applications/")
        tables=tables.replace("](unseen/","](../unseen/")
    for name,data in (("TABLES.md",tables),("measurements.sha256",pins)):
        path=root/name
        if mode=="write":
            path.write_bytes(data.encode("utf-8"))
        elif path.read_bytes()!=data.encode("utf-8"):
            raise ValueError(name)
    print("Verified 2,304 observations across 96 first-use jobs.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("write","verify","tables"))
    parser.add_argument("--command",type=Path)
    opt=parser.parse_args()
    check(HERE,opt.mode,opt.command.resolve() if opt.command else None)
