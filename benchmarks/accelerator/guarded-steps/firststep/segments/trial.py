"""First-import and process comparison with the earlier measured binaries."""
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
sys.path.insert(0,str(HERE))
from check import base as m, ensure

F,H,J,K=m.F,m.H,m.J,m.K
L=tuple(f"l{i}" for i in range(1,13))
M=tuple(f"m{i}" for i in range(1,13))
SKIPS=m.HERE/"skips"
ALL=F+H+J+K+L+M
SIZES=m.SIZES
METHODS=("solve","control","released","old","new","tool","direct","combined","checked","fast")
LOCAL=("lib.rs","kernel.rs","build.py","gaps.rs","floors.rs","wraps.rs","invariants.rs",
       "trial.py","check.py","PLAN.md")


def source(k):
    if k in M:
        return HERE/"unseen"/(k+".py")
    return SKIPS/"unseen"/(k+".py") if k in L else m.source(k)


def kind(k):
    return "bytes" if k in L[6:]+M[6:] else m.kind(k)


def candidate():
    paths=[HERE/x for x in LOCAL]
    paths.extend([SKIPS/"candidate.sha256",SKIPS/"sealed.sha256"])
    paths.extend(m.ROOT/row.split("  ")[1] for row in (SKIPS/"candidate.sha256").read_text().splitlines())
    paths.extend(source(k) for k in L)
    return "".join(f"{m.digest(p)}  {p.relative_to(m.ROOT).as_posix()}\n" for p in sorted(paths))


def verify_sources():
    parents=m.verify_sources()
    frozen=candidate().encode("ascii")
    assert frozen==(HERE/"candidate.sha256").read_bytes()
    seal="".join(f"{m.digest(source(k))}  {k}.py\n" for k in sorted(M)).encode("ascii")
    assert seal==(HERE/"sealed.sha256").read_bytes()
    assert sha256(seal).hexdigest() in (HERE/"PLAN.md").read_text()
    return parents+[sha256(b).hexdigest() for b in (frozen,seal)]


def old_hashes(system,turn):
    root=SKIPS if system=="Darwin" else SKIPS/"linux"
    with (root/f"measurements/pass-{turn}.jsonl").open(encoding="ascii") as stream:
        pins=json.loads(next(stream))["binaries"]
    pins["previous"]=pins.pop("new")
    pins["command"]=pins.pop("combined")
    return pins


def lengths(k):
    return SIZES if k in M else SIZES[1:2]


def plan(turn):
    rng=Random(5729912)
    jobs=[]
    for i,k in enumerate(ALL):
        seed=(34_155_921,60_714_929)[turn-1]+i
        for n in lengths(k):
            order=[]
            for _ in range(3):
                group=list(METHODS)
                rng.shuffle(group)
                order.extend(group)
            jobs.append((k,n,seed,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def reference(k,n,seed,data):
    if k not in L+M:
        return m.reference(k,n,seed,data)
    path=source(k)
    ns={"__name__":"trial","__file__":str(path)}
    exec(compile(path.read_bytes(),str(path),"exec"),ns)
    params=(seed,n) if kind(k)=="range" else (data,seed)
    value=m.valid(ns["solve"](*params))
    other=m.valid(ns["control"](*params))
    assert type(other)==type(value) and other==value,(k,n,seed)
    return value


def diagnostic(module,k,n,seed,data,answer):
    code=source(k).read_bytes()
    if kind(k)=="step":
        result,route,counts=module.step_report(code,seed,n)
    else:
        params=(seed,n) if kind(k)=="range" else (data,seed)
        result,route,counts=module.report(code,"solve",*params)
    assert type(result)==type(answer) and m.valid(result)==answer
    ensure(kind(k),route,counts,n)
    return [route,list(counts)]


def c_source(k):
    if k in L+M:
        cc=m.cc_loop if kind(k)=="range" else m.cc_bytes
        return cc.translate(source(k).read_text(encoding="ascii")).encode("ascii")
    return m.c_source(k)


def make(folder,k):
    c=folder/(k+".c")
    c.write_bytes(c_source(k))
    for method in ("checked","fast"):
        flag=["-DCHECKED"] if method=="checked" else []
        assert m.child(["cc",*m.CFLAGS,*flag,c,"-o",folder/(k+"-"+method)])==b""
    return m.digest(c)


def arguments(k,n,seed,path):
    return [path,str(seed)] if kind(k)=="bytes" else [str(seed),str(n)]


def combined(folder,k,n,seed,path):
    name=[] if kind(k)=="step" else ["solve"]
    return [folder/"firststep",kind(k),source(k),*name,*arguments(k,n,seed,path)]


def observe(release,tools,previous,current,tmp,k,n,seed,path,method,answer):
    inputs=arguments(k,n,seed,path)
    if method in METHODS[:5]:
        target=release if method=="released" else previous if method=="old" else current
        action=method if method in METHODS[:2] else "extension"
        cmd=[sys.executable,"-IBS","-bb",m.HERE/"request.py",target,source(k),
             kind(k),action,str(seed),str(n),path]
    elif method in ("combined","direct"):
        cmd=combined(current if method=="combined" else previous,k,n,seed,path)
    elif method=="tool":
        name=[] if kind(k)=="step" else ["solve"]
        cmd=[tools/m.TOOLS[kind(k)],source(k),*name,*inputs]
    else:
        cmd=[tmp/(k+"-"+method),*inputs]
    start=perf_counter_ns()
    response=m.child(cmd)
    elapsed=perf_counter_ns()-start
    setup=call=None
    if method in METHODS[:5]:
        first,sep,response=response.partition(b"\n")
        setup,call=map(int,first.split())
        assert sep and 0<call<=call+setup<=elapsed
        assert (setup>0)==(method in ("new","old","released"))
    assert response==(repr(answer)+"\n").encode("ascii") and elapsed>0,(k,n,method,response)
    return [elapsed,setup,call]


def collect(turn,release,tools,previous,current,dest):
    pins=verify_sources()
    sys.path.insert(0,str(current))
    import firststep
    module=Path(firststep.__file__).resolve()
    assert module.parent==current
    binaries={key:m.digest(tools/key) for key in m.TOOLS.values()}
    binaries["extension"]=m.digest(release/"firststep.abi3.so")
    binaries.update(previous=m.digest(previous/"firststep.abi3.so"),command=m.digest(previous/"firststep"))
    assert binaries==old_hashes(platform.system(),turn)
    binaries.update(new=m.digest(module),combined=m.digest(current/"firststep"))
    cc=m.child(["cc","--version"]).decode("utf-8").splitlines()[0]
    rust=m.child(["rustc","-V"]).decode("ascii").strip()
    dest.mkdir(parents=True,exist_ok=True)
    target=dest/f"pass-{turn}.jsonl"
    with TemporaryDirectory() as d,target.open("x",encoding="ascii") as stream:
        tmp=Path(d)
        raw={n:m.data(turn,n) for n in SIZES}
        hashes=[]
        for n in SIZES:
            file=tmp/f"input-{n}"
            file.write_bytes(raw[n])
            hashes.append(m.digest(file))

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
            line=(repr(answer)+"\n").encode("ascii")
            assert m.child([tmp/(k+"-checked"),*arguments(k,n,seed,file)])==line
            exe,*rest=combined(current,k,n,seed,file)
            meta=" ".join(map(str,[work[0],*work[1]]))+"\n"
            assert m.child([exe,"--report",*rest])==meta.encode("ascii")+line
            values=[observe(release,tools,previous,current,tmp,k,n,seed,file,method,answer) for method in order]
            save([k,n,seed,answer,work,order,values])
            print(turn,i,k,n,work[0],flush=True)
    return target


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("turn",type=int,choices=(1,2))
    for key in ("release","tools","previous","current","destination"):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    print(collect(a.turn,a.release.resolve(),a.tools.resolve(),a.previous.resolve(),a.current.resolve(),a.destination.resolve()))
