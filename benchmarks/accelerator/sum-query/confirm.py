"""Measure exact sum comprehensions from subprocess launch through result and exit."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import platform
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check
import control
from speedups.sum_query import _parse

MANIFEST="910ceab7b48b8772729256805df5d6ebaede4098942798f75b857d71a69bb4d3"
VERSION="0.24.0"
REVISION="0e672050334076ebb7bc30cc3c390bd451d9f935"
SIZES=("small","middle","large")
TARGETS={3:(4,72,300),4:(4,24,72)}
CONTROL=(1,16,64,96)


def digest(raw):
    return sha256(raw).hexdigest()


def seal(folder):
    out=[]
    for name in sorted(check.NAMES):
        for filename in ("README.md","check.py","workload.py"):
            s=name+"/"+filename
            out.append(f"{digest((folder/s).read_bytes())}  {s}\n")
    return digest("".join(out).encode("ascii"))


def specs():
    for folder,base in (("applications",661823),("new",721309)):
        for rank,size in enumerate(SIZES):
            for i,k in enumerate(check.NAMES):
                yield folder,k,size,base+71*rank+i
    for n in CONTROL:
        yield "control","independent",str(n),2702+n


def modes(folder):
    return "ADUX" if folder in ("applications","corpus") else "ADU"


def jobs(turn):
    order=list(range(144+len(CONTROL)))
    random.Random(948113).shuffle(order)
    return order if turn==1 else order[::-1]


def sequence(number, folder, turn):
    rng=random.Random(559373+number)
    out=[]
    for _ in range(5):
        group=list(modes(folder))
        rng.shuffle(group)
        out.extend(group)
    return "".join(out if turn==1 else out[::-1])


def make(i,spec):
    folder,k,size,seed=spec
    app=control if folder=="control" else check.load(folder,k)
    names,edges,expr=_parse(app.SOURCE)
    n=int(size) if folder=="control" else TARGETS[len(names)][SIZES.index(size)]
    data=app.generate(seed,n)
    assert set(data)==set(names)
    result=check.Accelerator(verify=True).sum_query(app.SOURCE,data)
    if folder=="applications":
        assert check.load("specialists",k).solve(data)==result
    if folder=="control":
        assert control.closed(data)==result
    counts=[len(data[name]) for name in names]
    assert all(1<=v<=n for v in counts)
    if prod(counts)<=100000:
        assert app.direct(data)==result
    raw=json.dumps(data,sort_keys=True,separators=(",",":")).encode("ascii")
    answer=(str(result)+"\n").encode("ascii")
    j=dict(id=i,folder=folder,name=k,size=size,n=n,seed=seed,rows=counts,
           filters=sum(e[2]!="*" for e in edges),choices=prod(counts),length=len(raw),
           source=digest(raw),formula=digest(app.SOURCE.encode("ascii")),answer=digest(answer))
    return j,raw,answer


def runtime(exe):
    script="""from importlib.metadata import version
import pathlib,platform,sys,hashlib,json
import speedups
p=pathlib.Path(speedups.__file__).resolve().parent
assert p.is_relative_to(pathlib.Path(sys.prefix).resolve())
print(json.dumps(dict(python=platform.python_version(),version=version("speedups-lab"),
    system=platform.system(),arch=platform.machine(),
    modules={n:hashlib.sha256((p/(n+".py")).read_bytes()).hexdigest()
             for n in ("__init__","accelerator","sum_query","_groups","_moments")})))
"""
    meta=json.loads(subprocess.check_output([exe,"-I","-B","-c",script]))
    assert meta["version"]==VERSION,meta
    return meta


def trial(exe, index, folder, name, seq, expected):
    values=[]
    for m in seq:
        command=[exe,"-I","-B",HERE/"run.py",m,folder,name,index]
        start=perf_counter_ns()
        result=subprocess.run(command,capture_output=True,timeout=300)
        elapsed=perf_counter_ns()-start
        if result.returncode or result.stderr or result.stdout!=expected:
            raise RuntimeError((folder,name,m,result.returncode,result.stderr[-300:]))
        values.append(elapsed)
    return values


def run(opts):
    exe=opts.python.absolute()
    turn=opts.turn
    meta=runtime(exe)
    if not opts.smoke:
        assert seal(HERE/"new")==MANIFEST
    meta.update(turn=turn,reserved=MANIFEST,revision=REVISION)
    all_specs=list(specs())
    trials=jobs(turn) if not opts.smoke else [0,12,22,34,144]
    with TemporaryDirectory() as tmp,opts.dest.open("x",encoding="ascii") as out:
        print(json.dumps(meta,separators=(",",":")),file=out,flush=True)
        path=Path(tmp)/"job.json"
        for step,i in enumerate(trials,1):
            j,raw,answer=make(i,all_specs[i])
            path.write_bytes(raw)
            seq=sequence(i,j["folder"],turn) if not opts.smoke else modes(j["folder"])
            times=trial(exe,path,j["folder"],j["name"],seq,answer)
            print(json.dumps(dict(job=j,sequence=seq,ns=times),separators=(",",":")),file=out,flush=True)
            print(step,i,j["folder"],j["name"],j["size"],j["choices"],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("turn",type=int,choices=(1,2))
    parser.add_argument("python",type=Path,help="path to the installed virtual environment interpreter")
    parser.add_argument("dest",type=Path)
    parser.add_argument("--smoke",action="store_true")
    run(parser.parse_args())
