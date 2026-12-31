"""Measure whole commands from the installed Python wheel in clean environments."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model

SIZES=("short","middle","large","trillion")
TARGETS={"middle":25000, "large":2500000}
REVISION="f7a30c644f1cc18b6f95456c4ef8192de51af426"
VERSION="0.26.0"


def encode(data):
    return json.dumps(data,separators=(",",":")).encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def specs():
    for scale in SIZES:
        for i,k in enumerate(model.NAMES):
            yield "loop",k,scale,509713+i


def order(turn):
    ids=list(range(96))
    Random(804021).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def modes(spec):
    return "AMX"+("D" if spec[2]!="trillion" else "")


def plan(i,spec,turn):
    rng=Random(617901+i)
    out=[]
    for _ in range(5):
        row=list(modes(spec))
        rng.shuffle(row)
        out.extend(row)
    return "".join(out if turn==1 else out[::-1])


def describe(source, params):
    # Use the package reader in the checkout to reconstruct the input.
    sys.path.insert(0,str(HERE.parents[2]))
    try:
        from speedups.range_sum import _read
    finally:
        sys.path.pop(0)
    bounds,expr=_read(source,params)
    model.validate(bounds,expr)
    return bounds,expr


def size(app,seed,scale):
    if scale=="short":
        return 4
    if scale=="trillion":
        return 10**12
    def count(n):
        bounds,_=describe(app.SOURCE,app.generate(seed,n))
        return model.oracle(bounds,1)
    left,right=0,4
    while count(right)<TARGETS[scale]:
        left,right=right,2*right
        assert right<=10**12
    while right-left>1:
        mid=(left+right)//2
        if count(mid)>=TARGETS[scale]:
            right=mid
        else:
            left=mid
    assert count(right-1)<TARGETS[scale]<=count(right)
    return right


def make(spec):
    f,k,scale,seed=spec
    app=model.load(f,k)
    n=size(app,seed,scale)
    params=app.generate(seed,n)
    bounds,expr=describe(app.SOURCE,params)
    assert params==app.generate(seed,n) and bounds[0]==(n,)
    expected=model.oracle(bounds,expr)
    assert app.specialist(params)==expected
    if scale in ("short","middle"):
        assert app.direct(params)==expected
    raw=encode(params)
    answer=encode(expected)+b"\n"
    record=dict(folder=f,name=k,scale=scale,seed=seed,d=len(bounds),n=n,
                points=model.oracle(bounds,1),formula=digest(app.SOURCE.encode("ascii")),
                payload=digest(raw),answer=digest(answer),length=len(raw))
    return record,raw,answer


def runtime(exe):
    script="""import hashlib,json,pathlib,platform,sys
from importlib.metadata import version
import speedups
directory=pathlib.Path(speedups.__file__).resolve().parent
assert directory.is_relative_to(pathlib.Path(sys.prefix).resolve())
print(json.dumps(dict(python=platform.python_version(),version=version("speedups-lab"),
    system=platform.system(),arch=platform.machine(),
    modules={name:hashlib.sha256((directory/(name+".py")).read_bytes()).hexdigest()
        for name in ("__init__","accelerator","range_sum","_power_sums","_range_check")})))
"""
    meta=json.loads(subprocess.check_output([exe,"-I","-B","-c",script]))
    assert meta["version"]==VERSION
    return meta


def run(opts):
    exe=opts.python.absolute()
    turn=opts.turn
    meta=runtime(exe)
    meta.update(turn=turn,revision=REVISION)
    all_jobs=list(specs())
    with opts.dest.open("xb") as out,TemporaryDirectory() as d:
        out.write(encode(meta)+b"\n")
        path=Path(d)/"params.json"
        for count,i in enumerate(order(turn),1):
            spec=all_jobs[i]
            job,raw,expected=make(spec)
            path.write_bytes(raw)
            calls=plan(i,spec,turn)
            readings=[]
            for tag in calls:
                command=[exe,"-IB",HERE/"range_once.py",tag,spec[1],path]
                start=perf_counter_ns()
                reply=subprocess.run(command,capture_output=True,timeout=120)
                elapsed=perf_counter_ns()-start
                if reply.returncode or reply.stderr or reply.stdout!=expected:
                    raise RuntimeError((spec,tag,reply.returncode,reply.stderr[-320:]))
                readings.append(elapsed)
            record=dict(id=i,job=job,sequence=calls,ns=readings)
            out.write(encode(record)+b"\n")
            out.flush()
            print(count,i,spec[0],spec[1],spec[2],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2))
    p.add_argument("python",type=Path)
    p.add_argument("dest",type=Path)
    run(p.parse_args())
