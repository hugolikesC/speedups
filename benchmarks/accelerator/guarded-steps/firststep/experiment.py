"""Compare a first import and answer to ready Python and standalone executables."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import platform
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
BYTES=ROOT/"bytes"
NATIVE=ROOT/"first-process/native"
ENGINE=NATIVE/"hybrid"
LOOPS=ENGINE/"binding/ordinary/command"
sys.path[:0]=[str(BYTES),str(LOOPS),str(NATIVE)]
import cc_loop
import cc_bytes
import ccontrol
from measure import child, digest, valid, CFLAGS

F=tuple(f"f{i}" for i in range(1,11))
H=tuple(f"h{i}" for i in range(1,13))
J=tuple(f"j{i}" for i in range(1,13))
K=tuple(f"k{i}" for i in range(1,13))
ALL=F+H+J+K
SIZES=(64,1_000_000,4_000_000)
METHODS=("solve","control","extension","direct","checked","fast")
TOOLS={"range":"looprun","bytes":"bytestep","step":"stepfast"}
LOCAL=("lib.rs","binding.c","build.py","test.py","experiment.py","request.py","PLAN.md")
FILES={HERE:LOCAL,BYTES:("build.py","main.rs","measure.py","cc_bytes.py","jit.rs","scan.rs","tables.rs"),
       LOOPS:("cc_loop.py","lower.rs","main.rs","release.py"),
       NATIVE:("compiler.rs","reader.rs","ccontrol.py"),
       ENGINE:("lib.rs","interpreter.rs","proof.rs","Cargo.toml","Cargo.lock","main.rs")}


def source(k):
    if k in F:
        return ENGINE/"unseen"/(k+".py")
    if k in H:
        return LOOPS/"unseen"/(k+".py")
    if k in J:
        return BYTES/"unseen"/(k+".py")
    return HERE/"unseen"/(k+".py")


def kind(k):
    return "step" if k in F else "bytes" if k in J+K[6:] else "range"


def candidate():
    paths=[d/name for d,names in FILES.items() for name in names]
    paths.extend(source(k) for k in F+H+J)
    return "".join(f"{digest(p)}  {p.relative_to(ROOT).as_posix()}\n" for p in sorted(paths))


def verify_sources():
    frozen=candidate().encode("ascii")
    assert frozen==(HERE/"candidate.sha256").read_bytes()
    records="".join(f"{digest(source(k))}  {k}.py\n" for k in sorted(K)).encode("ascii")
    assert records==(HERE/"sealed.sha256").read_bytes()
    assert sha256(records).hexdigest() in (HERE/"PLAN.md").read_text()
    return [sha256(b).hexdigest() for b in (frozen,records)]


def data(turn,n):
    return Random(3114828+turn*11+n).randbytes(n)


def plan(turn):
    rng=Random(340225)
    jobs=[]
    for i,k in enumerate(ALL):
        seed=(34_155_921,60_714_929)[turn-1]+i
        for n in (SIZES if k in K else SIZES[:2]):
            order=[]
            for _ in range(3):
                group=list(METHODS)
                rng.shuffle(group)
                order.extend(group)
            jobs.append((k,n,seed,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def reference(k,n,seed,raw):
    path=source(k)
    ns={"__name__":"bench","__file__":str(path)}
    exec(compile(path.read_bytes(),str(path),"exec"),ns)
    if kind(k)=="step":
        start=ns["initial"](seed)
        state=start
        update=ns["step"]
        for _ in range(n):
            state=update(*state)
        answer=valid(state)
        other=valid(ns["control"](start,n))
    else:
        args=(raw,seed) if kind(k)=="bytes" else (seed,n)
        answer=valid(ns["solve"](*args))
        other=valid(ns["control"](*args))
    assert answer==other,(k,n,seed)
    return answer


def diagnostic(module,k,n,seed,raw,answer):
    code=source(k).read_bytes()
    if kind(k)=="step":
        result,route,counts=module.step_report(code,seed,n)
    else:
        args=(raw,seed) if kind(k)=="bytes" else (seed,n)
        result,route,counts=module.report(code,"solve",*args)
    assert type(result)==type(answer) and valid(result)==answer
    return [route,list(counts)]


def c_source(k):
    adapter={"step":ccontrol,"range":cc_loop,"bytes":cc_bytes}[kind(k)]
    return adapter.translate(source(k).read_text(encoding="ascii")).encode("ascii")


def make(tmp,k):
    path=tmp/(k+".c")
    path.write_bytes(c_source(k))
    for m in ("checked","fast"):
        extra=["-DCHECKED"] if m=="checked" else []
        assert child(["cc",*CFLAGS,*extra,path,"-o",tmp/(k+"-"+m)])==b""
    return digest(path)


def arguments(k,seed,n,f):
    return [f,str(seed)] if kind(k)=="bytes" else [str(seed),str(n)]


def observe(folder,tools,tmp,k,n,seed,f,method,answer):
    path=source(k)
    if method in METHODS[:3]:
        cmd=[sys.executable,"-IBS","-bb",HERE/"request.py",folder,path,
             kind(k),method,str(seed),str(n),f]
    elif method=="direct":
        tool=tools/TOOLS[kind(k)]
        name=[] if kind(k)=="step" else ["solve"]
        cmd=[tool,path,*name,*arguments(k,seed,n,f)]
    else:
        cmd=[tmp/(k+"-"+method),*arguments(k,seed,n,f)]
    start=perf_counter_ns()
    response=child(cmd)
    elapsed=perf_counter_ns()-start
    setup=call=None
    if method in METHODS[:3]:
        first,sep,response=response.partition(b"\n")
        setup,call=map(int,first.split())
        assert sep and call>0 and 0<=setup and setup+call<=elapsed
        assert (setup>0)==(method=="extension")
    assert response==(repr(answer)+"\n").encode("ascii") and elapsed>0,(k,n,method,response)
    return [elapsed,setup,call]


def collect(turn,folder,tools,dest):
    pins=verify_sources()
    sys.path.insert(0,str(folder))
    import firststep
    module=Path(firststep.__file__).resolve()
    assert module.parent==folder
    binaries={k:digest(tools/k) for k in TOOLS.values()}
    binaries["extension"]=digest(module)
    cc=child(["cc","--version"]).decode("utf-8").splitlines()[0]
    rust=child(["rustc","-V"]).decode("ascii").strip()
    dest.mkdir(parents=True,exist_ok=True)
    target=dest/f"pass-{turn}.jsonl"
    with TemporaryDirectory() as d,target.open("x",encoding="ascii") as stream:
        tmp=Path(d)
        raw={n:data(turn,n) for n in SIZES}
        hashes=[]
        for n in SIZES:
            file=tmp/f"input-{n}"
            file.write_bytes(raw[n])
            hashes.append(digest(file))

        def save(row):
            print(json.dumps(row,separators=(",",":")),file=stream,flush=True)

        save(dict(turn=turn,python=platform.python_version(),cc=cc,rust=rust,
                  system=platform.system(),os=platform.mac_ver()[0] or platform.release(),
                  cpu=platform.machine(),binaries=binaries,sources=pins,data=hashes))
        for k in (ALL if turn==1 else ALL[::-1]):
            save([k,make(tmp,k)])
        print("Dedicated controls ready",turn,flush=True)
        for i,(k,n,seed,order) in enumerate(plan(turn),1):
            file=tmp/f"input-{n}"
            answer=reference(k,n,seed,raw[n])
            work=diagnostic(firststep,k,n,seed,raw[n],answer)
            assert child([tmp/(k+"-checked"),*arguments(k,seed,n,file)])==(
                repr(answer)+"\n").encode("ascii")
            values=[observe(folder,tools,tmp,k,n,seed,file,method,answer) for method in order]
            save([k,n,seed,answer,work,order,values])
            print(turn,i,k,n,work[0],flush=True)
    return target


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("turn",type=int,choices=(1,2))
    for key in ("extension","commands","destination"):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    print(collect(a.turn,a.extension.resolve(),a.commands.resolve(),a.destination.resolve()))
