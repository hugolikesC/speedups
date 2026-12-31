"""Time a fresh process for every job. Use only trusted benchmark sources."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from speedups.accelerator import Accelerator

VERSION="0.27.0"
REVISION="f550580c93e4c8b9b2e1e46db1f48e8867446491"
FAMILIES=("sum","ranges","step","walk")
SIBLINGS=("query-command","range-command","step-command","walk-command")
NAMES=("D","G","R","V","AA","AE")
SCALES=("short","middle","large")
ROWS={2:(4,512,2048),3:(4,64,160),4:(4,20,48)}
TIMES=(12,200000,2000000)
ROUTES=((24,3,6),(2048,64,4096),(4096,128,16384))
MODULES=("__init__","accelerator","walk","periodic","range_sum","_power_sums",
         "_range_check","sum_query","_formula_check","_groups","_moments")
KEY="c085c12aaeea205e965c26293eff76fe4ca32f535e9d114f644b2ced94d54db5"


def digest(raw):
    return sha256(raw).hexdigest()


def packed(value):
    return json.dumps(value,separators=(",",":"),sort_keys=True).encode("ascii")


def manifest(folder="new"):
    files=[]
    for index in range(4):
        for name in sorted(NAMES):
            for file in ("README.md","check.py","workload.py" if folder=="new" else "specialist.py"):
                key=f"q{13+index}/{name}/{file}"
                files.append(f"{digest((HERE/folder/key).read_bytes())}  {key}\n")
    return digest("".join(files).encode("ascii"))


def load(file):
    spec=spec_from_file_location("_controlled_job",file)
    value=module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


ranges=load(HERE.parent/"range-sums"/"launch.py")


def specs():
    for level in range(3):
        for index,family in enumerate(FAMILIES):
            for offset,name in enumerate(NAMES):
                yield family,name,SCALES[level],972517+6*index+offset


def order(turn):
    ids=list(range(72))
    Random(789137).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def sequence(i,turn,methods="CSPD"):
    rng=Random(811012+i)
    plan=[]
    for _ in range(5):
        row=list(methods)
        rng.shuffle(row)
        plan.extend(row)
    return "".join(plan if turn==1 else plan[::-1])


def inputs(i,spec,direct=True):
    family,name,scale,seed=spec
    level=SCALES.index(scale)
    index=FAMILIES.index(family)
    suffix=Path(f"q{13+index}")/name
    file=HERE/"new"/suffix/"workload.py"
    app=load(file)
    engine=Accelerator(verify=True)
    expr=getattr(app,"SOURCE","")
    if family=="sum":
        d=len(app.generate(seed,1))
        n=ROWS[d][level]
        dims=(n,)
        payload=app.generate(seed,n)
        assert len(payload)==d and all(len(tab)==n for tab in payload.values())
        expect=engine.sum_query(expr,payload)
        size=f"{d} × {n} rows"
    elif family=="ranges":
        n=ranges.size(app,seed,scale)
        dims=(n,)
        payload=app.generate(seed,n)
        bounds,_=ranges.describe(expr,payload)
        count=ranges.model.oracle(bounds,1)
        size=f"{count:,} terms"
        expect=engine.range_sum(expr,payload)
        assert expect==app.specialist(payload)
    elif family=="step":
        dims=(TIMES[level],)
        payload=app.generate(seed,*dims)
        assert payload[2]==dims[0]
        expect=engine.advance(*payload)
        size=f"{dims[0]:,} ticks"
    else:
        dims=ROUTES[level]
        payload=app.generate(seed,*dims)
        assert (len(payload[0]),len(payload[2]),max(t for _,t in payload[2]))==dims
        expect=engine.walk(*payload)
        size=f"{dims[1]} paths ≤ {dims[2]:,}"
    args=(payload,) if index<2 else payload
    raw=packed(payload)
    answer=packed(expect)+b"\n"
    if direct:
        assert packed(app.direct(*args))+b"\n"==answer,(family,name,scale)
    assert raw==packed(app.generate(seed,*dims))==packed(payload)
    meta=dict(id=i,family=family,name=name,scale=scale,seed=seed,size=size,
              data=digest(raw),formula=digest(expr.encode("ascii")),result=digest(answer),
              length=len(raw),dimensions=dims)
    return meta,raw,answer,expr,file


def runtime(exe):
    script="""import hashlib,json,pathlib,platform,sys
from importlib.metadata import version
import speedups
p=pathlib.Path(speedups.__file__).resolve().parent
assert p.is_relative_to(pathlib.Path(sys.prefix).resolve())
print(json.dumps(dict(python=platform.python_version(),version=version("speedups-lab"),
    system=platform.system(),arch=platform.machine(),
    modules={k:hashlib.sha256((p/(k+".py")).read_bytes()).hexdigest() for k in sys.argv[1:]})))
"""
    meta=json.loads(subprocess.check_output([exe,"-I","-B","-c",script,*MODULES]))
    assert meta["version"]==VERSION
    return meta


def timed(cmd,answer,i,method):
    t=perf_counter_ns()
    x=subprocess.run(cmd,capture_output=True,timeout=300)
    elapsed=perf_counter_ns()-t
    if x.returncode or x.stderr or x.stdout!=answer:
        raise RuntimeError((i,method,x.returncode,x.stdout[:150],x.stderr[:250],answer[:150]))
    assert elapsed>0
    return elapsed


def measure(opts):
    exe=opts.python.absolute()
    programs=dict(zip(("combined",*FAMILIES),[v.absolute() for v in opts.programs]))
    meta=runtime(exe)
    def fingerprints():
        return {k:digest(v.read_bytes()) for k,v in programs.items()}
    files=fingerprints()
    key=manifest()
    assert key==(HERE/"RESERVED.txt").read_text().strip()
    meta.update(turn=opts.turn,fingerprint=key,files=files,revision=REVISION)
    jobs=list(specs())
    with TemporaryDirectory() as tmp, opts.dest.open("xb") as out:
        out.write(packed(meta)+b"\n")
        path=Path(tmp)/"input.json"
        for rank,i in enumerate(order(opts.turn),1):
            spec=jobs[i]
            family=spec[0]
            data,raw,answer,source,problem=inputs(i,spec,direct=opts.turn==1)
            path.write_bytes(raw)
            child=[exe,"-I","-B",HERE.parent/SIBLINGS[FAMILIES.index(family)]/"child.py"]
            args=[source,path] if family in ("sum","ranges") else [path]
            commands={"C":[programs["combined"],family,*args],"S":[programs[family],*args],
                      "P":[*child,"P",source,path],"D":[*child,"D",problem,path]}
            seq=sequence(i,opts.turn)
            ns=[timed(commands[m],answer,i,m) for m in seq]
            assert path.read_bytes()==raw
            out.write(packed(dict(job=data,sequence=seq,ns=ns))+b"\n")
            out.flush()
            print(rank,i,*spec[:3],flush=True)
    assert files==fingerprints()


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2))
    p.add_argument("python",type=Path)
    p.add_argument("programs",type=Path,nargs=5,help="combined, sum, ranges, step and walk binaries, in order")
    p.add_argument("dest",type=Path)
    measure(p.parse_args())
