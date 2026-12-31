"""Time fresh native and Python computations from process creation through exit."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cases
from cases import digest, packed
from hashlib import sha256

REVISION="d91b249cee028f8093a83f58e0a5f096fd9972ec"
VERSION="0.25.0"
SIZES = ("short", "middle", "large", "long")
TICKS=(12,200000,2000000,10**15)


def manifest():
    parts = []
    for name in sorted(cases.ALL):
        for fn in ("README.md","check.py","workload.py"):
            path = f"{name}/{fn}"
            h = sha256((HERE/"new"/path).read_bytes()).hexdigest()
            parts.append(f"{h}  {path}\n")
    return sha256("".join(parts).encode("ascii")).hexdigest()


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


def specs():
    for folder,base in (("new",581047),("applications",341053)):
        for scale in SIZES:
            for i,code in enumerate(cases.ALL):
                yield folder,code,scale,base+i


def methods(spec):
    return "APB"+("D" if spec[2]!="long" else "")+("X" if spec[0]=="applications" else "")


def order(turn):
    ids = list(range(192))
    Random(701059).shuffle(ids)
    return ids if turn == 1 else ids[::-1]


def sequence(i, spec, turn):
    r = Random(233667 + i)
    plan = []
    for _ in range(5):
        block = list(methods(spec))
        r.shuffle(block)
        plan.extend(block)
    return "".join(plan if turn == 1 else plan[::-1])


def inputs(i, spec):
    folder,name,scale,seed=spec
    module=cases.load(folder,name) if folder=="new" else cases.model.load(folder,name)
    ticks=TICKS[SIZES.index(scale)]
    args=module.generate(seed,ticks)
    assert args==module.generate(seed,ticks) and args[-1]==ticks
    expected=cases.model.oracle(*args)
    cases.model.validate(*args)
    if folder=="applications":
        assert cases.model.load("specialists",name).advance(*args)==expected
    if ticks<=200000:
        assert module.direct(*args)==expected
    raw=packed(args)
    answer=packed(expected)+b"\n"
    record=dict(id=i,folder=folder,name=name,scale=scale,seed=seed,ticks=ticks,
                fields=len(args[0]),period=len(args[1]),text=digest(packed(args[:2])),
                data=digest(raw),result=digest(answer),length=len(raw))
    src=""
    return record, raw, answer, src, Path(module.__file__).resolve()


def timed(cmd, answer, i, method):
    t = perf_counter_ns()
    x = subprocess.run(cmd, capture_output=True, timeout=300)
    elapsed = perf_counter_ns()-t
    if x.returncode or x.stderr or x.stdout != answer:
        raise RuntimeError((i,method,x.returncode,x.stdout[:150],x.stderr[:250],answer[:150]))
    assert elapsed > 0
    return elapsed


def measure(opts):
    exe = opts.python.absolute()
    fast, other = opts.primary.absolute(), opts.compare.absolute()
    meta = runtime(exe)
    files = dict(primary=digest(fast.read_bytes()), compare=digest(other.read_bytes()))
    sealed = manifest() if not opts.pilot else "pilot"
    if not opts.pilot:
        assert sealed == (HERE/"RESERVED.txt").read_text().strip()
    meta.update(turn=opts.turn, fingerprint=sealed, files=files,revision=REVISION)
    jobs = list(specs())
    ids = [96,120,168] if opts.pilot else order(opts.turn)
    with TemporaryDirectory() as tmp, opts.dest.open("xb") as out:
        out.write(packed(meta)+b"\n")
        path = Path(tmp)/"input.json"
        for rank,i in enumerate(ids,1):
            spec = jobs[i]
            data, raw, answer, source, problem = inputs(i,spec)
            path.write_bytes(raw)
            child = [exe, "-I", "-B", HERE/"child.py"]
            commands = {"P": [*child, "P", "", path], "D": [*child, "D", problem, path],
                        "A": [fast,path], "B": [other,"B",path], "X": [other,"X",spec[1],path]}
            seq = sequence(i,spec,opts.turn)
            ns = [timed(commands[m], answer, i, m) for m in seq]
            assert path.read_bytes() == raw
            out.write(packed(dict(job=data, sequence=seq, ns=ns))+b"\n")
            out.flush()
            print(rank, i, *spec[:3], flush=True)
    assert files == dict(primary=digest(fast.read_bytes()), compare=digest(other.read_bytes()))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2))
    p.add_argument("python",type=Path)
    p.add_argument("primary",type=Path)
    p.add_argument("compare",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("--pilot",action="store_true")
    measure(p.parse_args())
