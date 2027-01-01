"""Retest the exact input files and answers from Packet 1.2."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import runpy
from statistics import median
from subprocess import run,PIPE
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[2]/"first-command/expanded"
GROUPS=("legacy","grid","paired")
PROGRAMS=("original","speedups-packet")
BLOCKS=5
PRIOR="005b36b8ec18b13722abed81551b7bee3003735c03186969b4a6da23a2ae2509"


def stamp(data):
    return sha256(data).hexdigest()


def labels(kind):
    data=(OLD/"measurements"/f"{kind}-1.jsonl").read_bytes().splitlines()
    assert json.loads(data[0])["binaries"]["packet"]==PRIOR
    library={}
    for row in data[1:]:
        (mode,key,n,src,out),_=json.loads(row)
        assert library.setdefault((key,n),(src,out))==(src,out)
    assert len(library)==(48 if kind=="legacy" else 72)
    return library


def schedule(kind,turn,blocks=BLOCKS):
    rng=Random(7790623+37*blocks)
    plans=[]
    for (key,n),(src,out) in sorted(labels(kind).items()):
        indices=[]
        for i in range(blocks):
            block=[0,1]
            rng.shuffle(block)
            indices.extend(block)
        plans.append(([key,n,src,out],indices if turn==1 else indices[::-1]))
    rng.shuffle(plans)
    return plans if turn==1 else plans[::-1]


def record(kind,base,dest):
    initial=runpy.run_path(str(OLD/"launch.py"))
    inputs={(key,n):(packet,answer) for key,n,_,packet,answer in initial["inputs"](kind)}
    assert set(inputs)==set(labels(kind))
    bins=[(base/name).resolve() for name in PROGRAMS]
    checks=[stamp(p.read_bytes()) for p in bins]
    assert checks[0]==PRIOR
    with TemporaryDirectory() as temp:
        path=Path(temp)/"request.jsonl"
        for turn in (1,2):
            with (dest/f"earlier-{kind}-{turn}.jsonl").open("x",encoding="ascii") as f:
                print(json.dumps(dict(kind=kind,turn=turn,blocks=BLOCKS,binaries=checks)),file=f)
                for tag,order in schedule(kind,turn):
                    raw,want=inputs[tuple(tag[:2])]
                    assert [stamp(raw),stamp(want)]==tag[2:]
                    path.write_bytes(raw)
                    times=[]
                    for i in order:
                        cmd=[bins[i],path]
                        start=perf_counter_ns()
                        proc=run(cmd,stdout=PIPE,stderr=PIPE)
                        elapsed=perf_counter_ns()-start
                        assert proc.returncode==0 and proc.stdout==want and not proc.stderr,(tag,i,proc.stderr)
                        times.append(elapsed)
                    print(json.dumps([tag,times],separators=(",",":")),file=f,flush=True)
                print("Checked",kind,"pass",turn,len(inputs)*BLOCKS*2,"launches",flush=True)


def replay(kind,turn):
    lines=(HERE/"measurements"/f"earlier-{kind}-{turn}.jsonl").read_bytes().splitlines()
    head=json.loads(lines[0])
    assert head["kind"]==kind and head["turn"]==turn and head["blocks"]==BLOCKS
    assert len(head["binaries"])==2 and head["binaries"][0]==PRIOR
    rows=[]
    for line,(tag,order) in zip(lines[1:],schedule(kind,turn),strict=True):
        actual,times=json.loads(line)
        assert actual==tag and len(times)==len(order) and all(type(t) is int and t>0 for t in times)
        rows.append(dict(key=f"{tag[0]}-{tag[1]}",n=tag[1],
                  **{label:median(t for m,t in zip(order,times) if m==i)
                     for i,label in enumerate(("original","packet"))}))
    return head,rows


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=GROUPS)
    p.add_argument("base",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    args.dest.mkdir(exist_ok=True,parents=True)
    record(args.kind,args.base,args.dest)
