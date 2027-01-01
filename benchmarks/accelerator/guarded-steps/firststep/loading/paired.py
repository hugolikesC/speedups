"""Pair a complete first import with the same compiler deferred until needed."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
from shutil import copyfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import platform
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PATCH=BASE/"patchwork"
SEG=BASE/"segments"
sys.path.insert(0,str(PATCH))
import trial as w

NAMES=("full","deferred")
LIB="firststep.abi3.so"
BACKEND="firststep-complete.so"
FILES=("defer.h","build.py","paired.py","PLAN.md")
L=tuple(f"l{i}" for i in range(1,13))
M=tuple(f"m{i}" for i in range(1,13))
KNOWN=w.m.F+w.m.H+w.m.J+w.m.K+L+M


def encode(row):
    return json.dumps(row,separators=(",",":"))


def source(k):
    if k in w.N:
        return w.source(k)
    if k in L+M:
        return BASE/("segments" if k in M else "skips")/"unseen"/(k+".py")
    return w.m.source(k)


def kind(k):
    return "bytes" if k in L[6:]+M[6:]+w.N else w.m.kind(k)


def pins():
    return w.verify_sources()+[w.m.digest(HERE/f) for f in FILES]


def earlier(base,turn):
    path=base/f"measurements/pass-{turn}.jsonl"
    h=w.m.digest(path)
    assert h+"  measurements/"+path.name in (base/"measurements.sha256").read_text().splitlines()
    data=path.read_text("ascii").splitlines()
    return h,json.loads(data[0]),[json.loads(s) for s in data[1:] if s.count("[")>1]


def jobs(turn):
    first,y,rows=earlier(SEG,turn)
    second,z,more=earlier(PATCH,turn)
    assert (len(rows),len(more))==(94,132)
    data={n:w.m.data(turn,n) for n in w.m.SIZES}
    streams=w.inputs(turn)
    for record,raw in ((y,data),(z,streams)):
        assert record["turn"]==turn and record["system"]=="Darwin"
        assert record["data"]==[sha256(x).hexdigest() for x in raw.values()]
    data.update(streams)
    records={}
    for k,n,seed,answer,work,_,_ in rows+more:
        value=w.m.valid(tuple(answer) if isinstance(answer,list) else answer)
        assert (k,n) not in records
        records[k,n]=(seed,value,work)
    order=[(k,n) for k in KNOWN for n in (w.m.SIZES if k in M else (10**6,))]
    order.extend((k,n) for k in w.N for n in w.SIZES)
    assert len(order)==len(records)==226 and set(order)==set(records)
    rng=Random(764231)
    rng.shuffle(order)
    plan=[]
    for k,n in order:
        seq=[]
        for _ in range(3):
            block=list(NAMES)
            rng.shuffle(block)
            seq.extend(block)
        seed,answer,work=records[k,n]
        plan.append((k,n,seed,answer,work,seq if turn==1 else seq[::-1]))
    return [first,second],z["binaries"]["new"],data,plan if turn==1 else plan[::-1]


def load(name,path):
    spec=spec_from_file_location(name+".firststep",path)
    assert spec is not None
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert Path(mod.__file__).resolve()==path
    return mod


def report(mod,k,n,seed,data):
    code=source(k).read_bytes()
    if kind(k)=="step":
        return mod.step_report(code,seed,n)
    params=(seed,n) if kind(k)=="range" else (data,seed)
    return mod.report(code,"solve",*params)


def probe(modules,k,n,seed,data,answer,work):
    complete,deferred,alone=modules
    ref=report(complete,k,n,seed,data)
    value,route,counts=ref
    assert type(value)==type(answer) and value==answer
    assert work==[route,list(counts)],(k,n,work,ref)
    assert report(deferred,k,n,seed,data)==ref
    try:
        small=report(alone,k,n,seed,data)
    except ImportError as e:
        assert str(e)=="FirstStep companion unavailable"
        return 1
    assert small==ref
    return 0


def observe(folder,k,n,seed,length,path,answer):
    command=[sys.executable,"-IBS","-bb",BASE/"request.py",folder,source(k),
             kind(k),"extension",str(seed),str(length),path]
    start=perf_counter_ns()
    response=w.m.child(command)
    clock=perf_counter_ns()-start
    times,sep,payload=response.partition(b"\n")
    setup,call=map(int,times.split())
    assert setup>0 and 0<call<call+setup<=clock
    assert sep and payload==(repr(answer)+"\n").encode("ascii")
    return [clock,setup,call]


def collect(turn,full,lazy,dest):
    hashes=pins()
    logs,required,data,plan=jobs(turn)
    folders={"full":full,"deferred":lazy}
    paths=[full/LIB,lazy/LIB,lazy/BACKEND]
    files=[[w.m.digest(p),p.stat().st_size] for p in paths]
    assert files[0]==files[2] and files[0][0]==required
    assert files[1][1]<files[0][1] and full!=lazy
    dest.mkdir(parents=True,exist_ok=True)
    target=dest/f"pass-{turn}.jsonl"
    with TemporaryDirectory() as tmp,target.open("x",encoding="ascii") as stream:
        root=Path(tmp).resolve()
        copyfile(lazy/LIB,root/LIB)
        modules=[load(k,p) for k,p in zip(("complete","deferred","alone"),paths[:2]+[root/LIB])]
        for n,raw in data.items():
            (root/str(n)).write_bytes(raw)

        def save(row):
            print(encode(row),file=stream,flush=True)

        save(dict(turn=turn,python=platform.python_version(),os=platform.mac_ver()[0],
                  system=platform.system(),cpu=platform.machine(),files=files,
                  sources=hashes,logs=logs))
        for i,(k,n,seed,answer,work,order) in enumerate(plan,1):
            fallback=probe(modules,k,n,seed,data[n],answer,work)
            values=[observe(folders[name],k,n,seed,len(data[n]),root/str(n),answer) for name in order]
            save([k,n,seed,answer,work,fallback,order,values])
            print(turn,i,k,n,fallback,flush=True)
    return target


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("turn",type=int,choices=(1,2))
    for arg in ("full","deferred","destination"):
        cli.add_argument(arg,type=Path)
    a=cli.parse_args()
    print(collect(a.turn,a.full.resolve(),a.deferred.resolve(),a.destination.resolve()))
