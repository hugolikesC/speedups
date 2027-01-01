"""Measure the first request across multiple regions of independent byte data."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from runpy import run_path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import platform
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
EARLIER=BASE/"motifs"
sys.path.insert(0,str(HERE))
from check import base as m, ensure

N=tuple(f"n{i}" for i in range(1,13))
ALL=N
HELD=tuple(f"p{i}" for i in range(1,9))
KNOWN=("repeat","damaged","uniform")
SIZES={mode:10**6 for mode in HELD+KNOWN}
METHODS=("solve","control","released","old","new","tool","direct","combined","checked","fast")
LOCAL=("lib.rs","pieces.rs","stitch.rs","build.py","check.py","trial.py","PLAN.md")


def source(k):
    assert k in N
    return EARLIER/"unseen"/(k+".py")


def candidate():
    paths={HERE/x for x in LOCAL}
    paths.update({EARLIER/"candidate.sha256",EARLIER/"sealed.sha256"})
    paths.update(m.ROOT/row.split("  ")[1] for row in (EARLIER/"candidate.sha256").read_text().splitlines())
    paths.update(source(k) for k in N)
    return "".join(f"{m.digest(p)}  {p.relative_to(m.ROOT).as_posix()}\n" for p in sorted(paths))


def verify_sources():
    parents=m.verify_sources()
    frozen=candidate().encode("ascii")
    assert frozen==(HERE/"candidate.sha256").read_bytes()
    seal=m.digest(HERE/"panel.py")
    assert seal in (HERE/"PLAN.md").read_text()
    return parents+[sha256(frozen).hexdigest(),seal]


def old_hashes(system,turn):
    root=EARLIER if system=="Darwin" else EARLIER/"linux"
    with (root/f"measurements/pass-{turn}.jsonl").open(encoding="ascii") as stream:
        pins=json.loads(next(stream))["binaries"]
    return {"release":pins["previous"],"tool":pins["command"],
            "previous":pins["new"],"command":pins["combined"]}


def inputs(turn):
    # The panel is verified before collection. It is executed as trusted code.
    panel=run_path(str(HERE/"panel.py"))["inputs"](turn)
    assert tuple(panel)==HELD
    assert all(type(data)==bytes and len(data)==10**6 for data in panel.values())
    assert len(set(panel.values()))==len(HELD)
    rng=Random(3810523+turn)
    size=(17,43)[turn-1]
    word=rng.randbytes(size)
    raw=(word*(1+10**6//size))[:10**6]
    i=(371993,399983)[turn-1]
    panel["repeat"]=raw
    panel["damaged"]=raw[:i]+bytes([raw[i]^1])+raw[i+1:]
    panel["uniform"]=m.data(turn,10**6)
    return panel


def plan(turn):
    rng=Random(29557212)
    jobs=[]
    for i,k in enumerate(ALL):
        seed=(34_155_921,60_714_929)[turn-1]+i
        for mode in SIZES:
            order=[]
            for _ in range(3):
                group=list(METHODS)
                rng.shuffle(group)
                order.extend(group)
            jobs.append((k,mode,seed,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def reference(k,mode,seed,data):
    assert len(data)==SIZES[mode]
    path=source(k)
    ns={"__name__":"trial","__file__":str(path)}
    exec(compile(path.read_bytes(),str(path),"exec"),ns)
    value=m.valid(ns["solve"](data,seed))
    other=m.valid(ns["control"](data,seed))
    assert type(other)==type(value) and other==value,(k,mode,seed)
    return value


def diagnostic(module,k,mode,seed,data,answer):
    result,route,counts=module.report(source(k).read_bytes(),"solve",data,seed)
    assert type(result)==type(answer) and m.valid(result)==answer
    ensure("bytes",route,counts,SIZES[mode])
    return [route,list(counts)]


def c_source(k):
    return m.cc_bytes.translate(source(k).read_text(encoding="ascii")).encode("ascii")


def make(folder,k):
    c=folder/(k+".c")
    c.write_bytes(c_source(k))
    for method in ("checked","fast"):
        flag=["-DCHECKED"] if method=="checked" else []
        assert m.child(["cc",*m.CFLAGS,*flag,c,"-o",folder/(k+"-"+method)])==b""
    return m.digest(c)


def combined(folder,k,seed,path):
    return [folder/"firststep","bytes",source(k),"solve",path,str(seed)]


def observe(release,previous,current,tmp,k,mode,seed,path,method,answer):
    if method in METHODS[:5]:
        target=release if method=="released" else previous if method=="old" else current
        action=method if method in METHODS[:2] else "extension"
        cmd=[sys.executable,"-IBS","-bb",m.HERE/"request.py",target,source(k),
             "bytes",action,str(seed),str(SIZES[mode]),path]
    elif method=="tool":
        cmd=combined(release,k,seed,path)
    elif method in ("combined","direct"):
        cmd=combined(current if method=="combined" else previous,k,seed,path)
    else:
        cmd=[tmp/(k+"-"+method),path,str(seed)]
    start=perf_counter_ns()
    response=m.child(cmd)
    elapsed=perf_counter_ns()-start
    setup=call=None
    if method in METHODS[:5]:
        first,sep,response=response.partition(b"\n")
        setup,call=map(int,first.split())
        assert sep and 0<call<=call+setup<=elapsed
        assert (setup>0)==(method in ("new","old","released"))
    assert response==(repr(answer)+"\n").encode("ascii") and elapsed>0,(k,mode,method,response)
    return [elapsed,setup,call]


def collect(turn,release,previous,current,dest):
    pins=verify_sources()
    sys.path.insert(0,str(current))
    import firststep
    module=Path(firststep.__file__).resolve()
    assert module.parent==current
    binaries=dict(release=m.digest(release/"firststep.abi3.so"),tool=m.digest(release/"firststep"),
                  previous=m.digest(previous/"firststep.abi3.so"),command=m.digest(previous/"firststep"))
    assert binaries==old_hashes(platform.system(),turn)
    binaries.update(new=m.digest(module),combined=m.digest(current/"firststep"))
    cc=m.child(["cc","--version"]).decode("utf-8").splitlines()[0]
    rust=m.child(["rustc","-V"]).decode("ascii").strip()
    dest.mkdir(parents=True,exist_ok=True)
    target=dest/f"pass-{turn}.jsonl"
    with TemporaryDirectory() as d,target.open("x",encoding="ascii") as stream:
        tmp=Path(d)
        raw=inputs(turn)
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
            assert m.child([tmp/(k+"-checked"),file,str(seed)])==line
            exe,*rest=combined(current,k,seed,file)
            meta=" ".join(map(str,[work[0],*work[1]]))+"\n"
            assert m.child([exe,"--report",*rest])==meta.encode("ascii")+line
            values=[observe(release,previous,current,tmp,k,n,seed,file,method,answer) for method in order]
            save([k,n,seed,answer,work,order,values])
            print(turn,i,k,n,work[0],flush=True)
    return target


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("turn",type=int,choices=(1,2))
    for key in ("release","previous","current","destination"):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    print(collect(a.turn,a.release.resolve(),a.previous.resolve(),a.current.resolve(),a.destination.resolve()))
