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

SIZES=(12,200000,2000000,10**15)
REVISION="d91b249cee028f8093a83f58e0a5f096fd9972ec"
VERSION="0.25.0"


def encode(data):
    return json.dumps(data,separators=(",",":")).encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def specs():
    for folder,base in (("applications",613471),("new",817197)):
        for n in SIZES:
            for i,k in enumerate(model.NAMES):
                yield folder,k,n,base+i


def order(turn):
    ids=list(range(192))
    Random(597127).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def modes(spec):
    folder,_,ticks,_=spec
    return "AM"+("D" if ticks<10**15 else "")+("X" if folder=="applications" else "")


def plan(i,spec,turn):
    rng=Random(949343+i)
    out=[]
    for _ in range(5):
        row=list(modes(spec))
        rng.shuffle(row)
        out.extend(row)
    return "".join(out if turn==1 else out[::-1])


def make(spec):
    f,k,n,seed=spec
    app=model.load(f,k)
    args=app.generate(seed,n)
    model.validate(*args)
    assert args[-1]==n
    expected=model.oracle(*args)
    if f=="applications":
        assert model.load("specialists",k).advance(*args)==expected
    if n<=200000:
        assert app.direct(*args)==expected
    raw=encode(args)
    answer=encode(expected)+b"\n"
    record=dict(folder=f,name=k,ticks=n,seed=seed,d=len(args[0]),period=len(args[1]),
                state=digest(encode(args[:2])),payload=digest(raw),answer=digest(answer),length=len(raw))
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
        for name in ("__init__","accelerator","periodic")})))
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
        path=Path(d)/"step.json"
        for count,i in enumerate(order(turn),1):
            spec=all_jobs[i]
            job,raw,expected=make(spec)
            path.write_bytes(raw)
            calls=plan(i,spec,turn)
            readings=[]
            for tag in calls:
                command=[exe,"-IB",HERE/"step_once.py",tag,spec[0],spec[1],path]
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
