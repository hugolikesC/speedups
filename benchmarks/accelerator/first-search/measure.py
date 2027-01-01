"""Check each matrix on an independent model and time the complete matcher."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run,PIPE
import sys
from tempfile import TemporaryFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from documents import NAMES,inputs,cases,request,REV

METHODS=("Direct","Outside",*NAMES)
BLOCKS=7


def invoke(binary,action,records):
    with TemporaryFile() as data:
        length=0
        for job in records:
            data.write((json.dumps(job,separators=(",",":"))+"\n").encode("ascii"))
            length+=1
        data.seek(0)
        proc=run([str(binary.resolve()),action],stdin=data,stdout=PIPE,check=True)
    lines=proc.stdout.splitlines()
    assert tuple(json.loads(lines[0]))==METHODS
    assert json.loads(lines[-1])==length
    return [json.loads(x) for x in lines[1:-1]]


def plan(turn,labels,items):
    rng=Random(160013)
    jobs=[]
    for i,(meta,files,words) in enumerate(items):
        order=[]
        for _ in range(BLOCKS):
            block=[METHODS.index(k) for k in labels]
            rng.shuffle(block)
            order.extend(block)
        jobs.append((i,meta,order if turn==1 else order[::-1],files,words))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def record(binary,dest):
    checks=list(cases())
    items=list(inputs())
    assert len(checks)==875 and len(items)==172
    tests=chain((request(k,f,w) for k,f,w in checks),
                (request(f"job/{i}",f,w) for i,(_,f,w) in enumerate(items)))
    failures,=invoke(binary,"check",tests)
    assert set(failures)<=set(NAMES)
    labels=[name for name in METHODS if name not in failures]
    assert len(labels)>=3
    print("Correct",len(labels),"first failures",failures,flush=True)
    if not dest:
        return
    dest.mkdir(exist_ok=True,parents=True)
    for turn in (1,2):
        events=plan(turn,labels,items)
        raw=(request(f"job/{i}",f,w,order) for i,_,order,f,w in events)
        timings=invoke(binary,"time",raw)
        header=dict(turn=turn,source=REV,methods=labels,errors=failures,binary=sha256(binary.read_bytes()).hexdigest(),
                     host=platform.system(),cpu=platform.machine(),blocks=BLOCKS)
        with (dest/f"presence-{turn}.jsonl").open("x",encoding="ascii") as file:
            print(json.dumps(header),file=file)
            for (_,meta,order,*_),values in zip(events,timings,strict=True):
                assert len(order)==len(values) and min(values)>0
                print(json.dumps([meta,values],separators=(",",":")),file=file)
        print("Verified",sum(map(len,timings)),"answers in pass",turn,flush=True)


def replay():
    items=list(inputs())
    assert len(items)==172
    headers=[]
    tables=[]
    for turn in (1,2):
        saved=(HERE/f"measurements/presence-{turn}.jsonl").read_bytes().splitlines()
        head=json.loads(saved[0])
        labels=head["methods"]
        assert head["turn"]==turn and head["source"]==REV and head["blocks"]==BLOCKS
        assert head["host"]=="Darwin" and head["cpu"]=="arm64"
        assert len(bytes.fromhex(head["binary"]))==32
        assert set(head["errors"])<=set(NAMES) and labels==[k for k in METHODS if k not in head["errors"]]
        table={}
        for (_,meta,order,_,_),line in zip(plan(turn,labels,items),saved[1:],strict=True):
            expected,values=json.loads(line)
            assert expected==meta and len(values)==len(order)
            assert all(type(x) is int and x>0 for x in values)
            key=tuple(meta[:4])
            assert key not in table
            table[key]={k:median(t for j,t in zip(order,values) if j==METHODS.index(k)) for k in labels}
        assert len(table)==len(items)
        headers.append(head)
        tables.append(table)
    assert headers[0]==dict(headers[1],turn=1)
    return headers[0],tables


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("--dest",type=Path)
    args=p.parse_args()
    record(args.binary,args.dest)
