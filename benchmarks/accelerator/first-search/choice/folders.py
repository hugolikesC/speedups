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
from assemble import NAMES as METHODS
from documents import NAMES,cases,request,REV,verify,stamp
import runpy

BLOCKS=7
SIZES=((12,512,8),(384,768,64),(16,65536,256),(96,32768,1024))


def inputs():
    for i,name in enumerate(NAMES):
        make=runpy.run_path(str(HERE/"transfer"/name/"workload.py"))["generate"]
        for j,(count,length,k) in enumerate(SIZES):
            seed=80100239+257*j+i
            files,terms=make(seed,count,length,k)
            verify(files,terms)
            assert (files,terms)==make(seed,count,length,k),name
            assert len(files)==count and all(len(f)==length for f in files),name
            assert len(terms)==k and max(map(len,terms))<=64,name
            assert all(b"\n" not in t and b"\r" not in t for t in terms),name
            assert len(set(files))>=count//2 and len(set(terms))>=k//2,name
            # Two distinct hits and misses suffice. Stop once they are known.
            hits=misses=0
            for w in dict.fromkeys(terms):
                if any(w in f for f in files):
                    hits+=1
                else:
                    misses+=1
                if min(hits,misses)>=2:
                    break
            assert min(hits,misses)>=2,(name,k,hits,misses)
            yield ["new",name,name,k,count,count*length,stamp(files),stamp(terms)],files,terms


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
    rng=Random(92702051)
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
    more=runpy.run_path(str(HERE.parent/"command"/"check.py"))["more"]
    checks=list(chain(cases(),more(99612),more(341950)))
    items=list(inputs())
    assert len(checks)==1259 and len(items)==96
    print("Prepared",len(checks),"checks and",len(items),"jobs",flush=True)
    prepared=[]
    for i,(_,f,w) in enumerate(items):
        prepared.append(request(f"job/{i}",f,w))
        if (i+1)%24==0:
            print("Reference answers through job",i+1,flush=True)
    tests=chain((request(k,f,w) for k,f,w in checks),prepared)
    failures,=invoke(binary,"check",tests)
    assert not failures,failures
    labels=[name for name in METHODS if name not in failures]
    assert len(labels)>3
    print("Correct",len(labels),"first failures",failures,flush=True)
    if not dest:
        return
    dest.mkdir(exist_ok=True,parents=True)
    for turn in (1,2):
        events=plan(turn,labels,items)
        raw=(dict(prepared[i],Order=order) for i,_,order,f,w in events)
        timings=invoke(binary,"time",raw)
        header=dict(turn=turn,source=REV,methods=labels,errors=failures,binary=sha256(binary.read_bytes()).hexdigest(),
                     host=platform.system(),cpu=platform.machine(),blocks=BLOCKS)
        with (dest/f"combined-{turn}.jsonl").open("x",encoding="ascii") as file:
            print(json.dumps(header),file=file)
            for (_,meta,order,*_),values in zip(events,timings,strict=True):
                assert len(order)==len(values) and min(values)>0
                print(json.dumps([meta,values],separators=(",",":")),file=file)
        print("Verified",sum(map(len,timings)),"answers in pass",turn,flush=True)


def replay():
    items=list(inputs())
    assert len(items)==96
    headers=[]
    tables=[]
    for turn in (1,2):
        saved=(HERE/f"measurements/combined-{turn}.jsonl").read_bytes().splitlines()
        head=json.loads(saved[0])
        labels=head["methods"]
        assert head["turn"]==turn and head["source"]==REV and head["blocks"]==BLOCKS
        assert head["host"]=="Darwin" and head["cpu"]=="arm64"
        assert len(bytes.fromhex(head["binary"]))==32
        assert not head["errors"] and labels==[k for k in METHODS if k not in head["errors"]]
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
