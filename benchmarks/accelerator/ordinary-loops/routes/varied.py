"""Measure the cost of attempting translation on programs with varied operations."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
import platform
from random import Random
import runpy
from statistics import median
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_routes import BASE,NAMES,accelerate,loop_method,typed
from release036.loops import accelerate as old,loop_method as prior

INFO=runpy.run_path(str(BASE/"broader"/"check.py"))
METHODS=("original","previous","first")
BLOCKS=7


def cases(turn):
    seed=INFO["SEEDS"][turn-1]
    rng=Random(52950213)
    jobs=[]
    for key in NAMES:
        app,_,digest=INFO["load"](key)
        fn=app["total"]
        for n in INFO["LENGTHS"]:
            args,raw=INFO["prepare"](app,seed,n)
            stamp=sha256(digest.encode()+b"\0"+raw).hexdigest()
            routes=[prior(fn,*args),loop_method(fn,*args)]
            tag=[key,n,seed,stamp,*routes]
            order=list(chain.from_iterable(rng.sample(range(3),3) for _ in range(BLOCKS)))
            jobs.append((tag,order if turn==1 else order[::-1],fn,args))
    rng.shuffle(jobs)
    yield from jobs if turn==1 else jobs[::-1]


def record(turn,dest):
    with dest.open("x",encoding="ascii") as out:
        print(json.dumps(dict(turn=turn,version=platform.python_version(),
                            system=platform.system(),cpu=platform.machine())),file=out)
        for tag,order,fn,args in cases(turn):
            encoded=INFO["encode"](args)
            expect=fn(*args)
            assert type(expect) is int and encoded==INFO["encode"](args)
            durations=[]
            for k in order:
                if k==0:
                    start=perf_counter_ns()
                    result=fn(*args)
                elif k==1:
                    start=perf_counter_ns()
                    result=old(fn)(*args)
                else:
                    start=perf_counter_ns()
                    result=accelerate(fn)(*args)
                durations.append(perf_counter_ns()-start)
                assert typed(result)==typed(expect) and INFO["encode"](args)==encoded,(tag,k)
            print(json.dumps([tag,str(expect),durations],separators=(",",":")),file=out,flush=True)
    print("Checked",dest.name,flush=True)


def replay(version,turn):
    lines=(HERE/"measurements"/f"broader-{version}-{turn}.jsonl").read_bytes().splitlines()
    head=json.loads(lines[0])
    assert head["turn"]==turn and head["system"]=="Darwin" and head["cpu"]=="arm64"
    assert version in ("313","315") and head["version"].startswith(f"3.{version[1:]}.")
    data={}
    for (meta,order,fn,args),line in zip(cases(turn),lines[1:],strict=True):
        tag,want,times=json.loads(line)
        assert tag==meta and len(times)==len(order) and all(type(t) is int and t>0 for t in times)
        expect=fn(*args)
        assert type(expect) is int and str(expect)==want
        assert typed(expect)==typed(old(fn)(*args))==typed(accelerate(fn)(*args))
        key,n=meta[:2]
        assert (key,n) not in data
        data[key,n]=dict(before=tag[-2],after=tag[-1],
            **{METHODS[k]:median(t for i,t in zip(order,times) if i==k) for k in range(3)})
    assert len(data)==48
    return head,data


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("--turn",type=int,choices=(1,2),required=True)
    p.add_argument("--dest",type=Path,required=True)
    args=p.parse_args()
    args.dest.mkdir(exist_ok=True,parents=True)
    version=f"{sys.version_info.major}{sys.version_info.minor}"
    record(args.turn,args.dest/f"broader-{version}-{args.turn}.jsonl")
