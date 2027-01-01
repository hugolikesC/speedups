"""Replay first-use file scans and reconstruct comparisons on each platform."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure as m


def encode(row):
    return json.dumps(row,separators=(",",":"))


def read(root,folder=None,command=None):
    raw=root/"measurements"
    assert {p.name for p in raw.glob("*.jsonl")}=={"pass-1.jsonl","pass-2.jsonl"}
    pins=m.verify_sources()
    hashes=m.inputs.expected()
    data={f"{g}-{t}.bin":hashes[f"{g}-{t}.bin"] for t in (1,2) for g in m.inputs.SIZES}
    assert len(data)==len(hashes)==6
    platform=None
    jobs={}
    work={}
    transcript=[]
    checks=[]
    for t in (1,2):
        path=raw/f"pass-{t}.jsonl"
        text=path.read_bytes()
        checks.append(sha256(text).hexdigest()+"  measurements/"+path.name+"\n")
        assert text.endswith(b"\n") and b"\r" not in text
        lines=iter(text.decode("ascii").splitlines())
        first=next(lines)
        if platform is None:
            head=json.loads(first)
            platform={k:head[k] for k in ("python","cc","rust","system","os","cpu","command")}
            expected=("Darwin","arm64") if root==HERE else ("Linux","aarch64")
            assert (platform["system"],platform["cpu"])==expected
            assert len(bytes.fromhex(platform["command"]))==32
        assert first==encode(dict(turn=t,**platform,sources=pins,data=data))
        for k in (m.ALL if t==1 else m.ALL[::-1]):
            generated=sha256(m.c_source(k)).hexdigest()
            assert next(lines)==encode([k,generated])
        for k,g,seed,order in m.plan(t):
            line=next(lines)
            record=json.loads(line)
            f=f"{g}-{t}.bin"
            if folder is not None:
                answer=m.reference(k,(folder/f).read_bytes(),seed)
            else:
                answer=m.valid(tuple(record[3]) if type(record[3])==list else record[3])
            times=record[5]
            assert line==encode([k,g,seed,answer,order,times])
            assert len(times)==len(order)==18
            methods={name:[] for name in m.METHODS}
            methods.update({"inside_"+name:[] for name in m.METHODS[:4]})
            routes=set()
            for name,(elapsed,inner,used) in zip(order,times):
                assert type(elapsed)==int and elapsed>0
                methods[name].append(elapsed)
                if name in m.METHODS[:4]:
                    assert type(inner)==int and 0<inner<=elapsed
                    methods["inside_"+name].append(inner)
                    if name in m.METHODS[:2]:
                        assert used==name
                    else:
                        assert m.route(used,name)
                        if name=="automatic":
                            routes.add(used)
                else:
                    assert inner is None and used is None
            assert all(len(v)==3 for v in methods.values())
            assert len(routes)==1
            route=routes.pop()
            assert (route=="direct")== (g=="tiny")
            if command:
                assert folder
                for flags,method in (([],route),(["--native"],"native")):
                    s=m.child([command,"--report",*flags,m.source(k),"solve",folder/f,str(seed)])
                    expected=f"{method} {m.inputs.SIZES[g]}\n{answer!r}\n".encode("ascii")
                    assert s==expected,(k,g,seed,s,expected)
            scores={name:median(timings) for name,timings in methods.items()}
            for prefix in ("","inside_"):
                scores[prefix+"best"]=min(scores[prefix+"solve"],scores[prefix+"control"])
            index=(t,k,g)
            assert index not in jobs
            jobs[index]=scores
            work[index]=route
            transcript.append((t,k,g,seed,answer,order,route))
        assert next(lines,None) is None
    assert len(jobs)==144
    return platform,jobs,work,transcript,"".join(checks)


def compare(jobs,keys,g,prefix,name):
    def score(t,k,method):
        return jobs[t,k,g][prefix+method]
    ratios={(t,k):score(t,k,name)/score(t,k,"automatic") for t in (1,2) for k in keys}
    both=[min(ratios[t,k] for t in (1,2)) for k in keys]
    def total(t):
        return sum(score(t,k,name) for k in keys)/sum(score(t,k,"automatic") for k in keys)
    worst=min(ratios,key=ratios.get)
    t,k=worst
    return [*(f"{total(t):.6g}" for t in (1,2)),
        *(str(sum(ratios[t,k]>1 for k in keys)) for t in (1,2)),
        *(str(sum(x>limit for x in both)) for limit in (1,2,10)),
        f"{k} pass {t} {1/ratios[worst]:.6g}×"]


def render(head,jobs,work,linux=False):
    host="Debian ARM64" if linux else "macOS ARM64"
    path="../" if linux else ""
    groups=[("J",m.NEW),("I",m.DEV),("I+J",m.ALL)]
    out=[f"# ByteStep on {host}","",
         f"Generated from [two passes](measurements) with the [audit]({path}audit.py) and "
         f"the original [plan]({path}PLAN.md). Each cell uses a separate median of three "
         "measurements per file, method and input. The better Python score is selected "
         "per job and per clock. All times are in milliseconds.","",
         f"CPython {head['python']}, {head['cc']}, {head['rust']}, {head['system']} "
         f"{head['os']} {head['cpu']}. Executable SHA-256 \x60{head['command']}\x60.",""]
    for prefix,clock in (("","Process launch to exit"),("inside_","First calculation with bytes in memory")):
        labels=["solve","control","best","automatic","native"]
        if not prefix:
            labels+=["checked","fast"]
        out.extend(["## "+clock,"","Arithmetic means of per-file medians.","",
                    "| Panel | Input | Pass | "+" | ".join(labels)+" |",
                    "| --- | --- | ---: |"+" ---: |"*len(labels)])
        for label,keys in groups:
            for g in m.inputs.SIZES:
                for t in (1,2):
                    values=[sum(jobs[t,k,g][prefix+x] for k in keys)/len(keys)/1e6 for x in labels]
                    out.append(f"| {label} | {g} | {t} | "+" | ".join(f"{x:.6f}" for x in values)+" |")
        out.extend(["","Ratios divide control time by automatic time. Above one favors ByteStep. "
                    "Wins use a strict inequality. Both counts files that won on both passes. "
                    "Worst shows the largest automatic time divided by its control. A worst "
                    "ratio below one means the entire group improved.","",
                    "| Panel | Input | Control | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |",
                    "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
        for label,keys in groups:
            for g in m.inputs.SIZES:
                for name in labels:
                    if name in ("automatic","control"):
                        continue
                    scores=compare(jobs,keys,g,prefix,name)
                    out.append(f"| {label} | {g} | {name} | "+" | ".join(scores)+" |")
        out.append("")
    out.extend(["## Does the extra analysis pay for itself?","",
        "Group by the route actually used. Each row gives the number of files, then "
        "the mean forced native and automatic calculation times with bytes ready. "
        "A positive difference means automatic mode saved time. The native subset "
        "includes unsuccessful table searches. Differences also include timing variability.","",
        "| Panel | Input | Pass | Route | Files | Native ms | Automatic ms | Saved ms | Ratio |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |"])
    for label,keys in groups:
        for g in m.inputs.SIZES:
            for t in (1,2):
                for method in ("table","native","direct"):
                    subset=[k for k in keys if ("table" if "-" in work[t,k,g] else work[t,k,g])==method]
                    if not subset:
                        continue
                    n=len(subset)
                    a,b=[sum(jobs[t,k,g]["inside_"+x] for k in subset)/n/1e6 for x in ("native","automatic")]
                    out.append(f"| {label} | {g} | {t} | {method} | {n} | {a:.6f} | {b:.6f} | {a-b:.6f} | {a/b:.6g} |")
    out.extend(["","## Individual files","",
        "Each ratio is the smaller of the two pass ratios. Input reading is included "
        "for the first two comparisons. The remaining comparisons start with the bytes "
        "in memory. A table or sparse suffix gives the number of control states.","",
        "| File | Input | Route 1 | Route 2 | Python | Fast C | Ready Python | Ready native |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: |"])
    for k in m.NEW+m.DEV:
        directory="unseen" if k in m.NEW else "examples"
        for g in m.inputs.SIZES:
            ratios=[min(jobs[t,k,g][pre+name]/jobs[t,k,g][pre+"automatic"] for t in (1,2))
                    for pre,name in (("","best"),("","fast"),("inside_","best"),("inside_","native"))]
            out.append(f"| [{k}]({path}{directory}/{k}.py) | {g} | {work[1,k,g]} | {work[2,k,g]} | "+
                       " | ".join(f"{x:.6g}" for x in ratios)+" |")
    return "\n".join(out)+"\n"


def main():
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("write","verify","tables"))
    p.add_argument("--inputs",type=Path)
    p.add_argument("--command",type=Path)
    p.add_argument("--linux",action="store_true",help="require both platform archives")
    args=p.parse_args()
    with TemporaryDirectory() as d:
        folder=None
        exe=args.command.resolve() if args.command else None
        if args.mode!="tables" or exe:
            if args.inputs:
                folder=args.inputs.resolve()
                m.inputs.verify(folder)
            else:
                folder=Path(d)
                m.inputs.create(folder)
        first=None
        both=args.linux or (HERE/"linux/measurements.sha256").exists()
        for root in ((HERE,HERE/"linux") if both else (HERE,)):
            head,jobs,work,trace,checks=read(root,folder if first is None else None,
                                            exe if first is None else None)
            if first is None:
                first=trace
            else:
                assert trace==first
            for name,text in (("TABLES.md",render(head,jobs,work,root!=HERE)),
                              ("measurements.sha256",checks)):
                path=root/name
                data=text.encode("utf-8")
                if args.mode=="write":
                    path.write_bytes(data)
                elif path.read_bytes()!=data:
                    raise ValueError(path)
            print("Verified 2,592 observations on",head["system"])
        if both:
            print("All 144 paired inputs, schedules, answers and execution routes correspond.")


if __name__=="__main__":
    main()
