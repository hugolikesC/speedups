"""First-use timings for the native command, the Python stack and C from source."""
from argparse import ArgumentParser
import json
from pathlib import Path
import platform
from random import Random
from subprocess import PIPE, run
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import collect_loops as previous
import cc_loop as c
from collect_loops import digest, pins, result

DEV = previous.NAMES
NEW = tuple("h"+str(i) for i in range(1,13))
ALL = DEV + NEW
SIZES = (8,1_000_000)
METHODS = ("plain","expert","source","installed","looprun","checked","fast","build")
FILES = ("build.py","main.rs","lower.rs","check.py","cc_loop.py","time_jobs.py","PLAN.md")
CFLAGS = ("-std=c11","-O3")


def program(k):
    if k in NEW:
        return HERE/"unseen"/(k+".py")
    return previous.path(k)


def sources():
    current, frozen = pins(HERE, FILES)
    blind, unseen = pins(HERE/"unseen", (k+".py" for k in NEW))
    assert frozen.encode("ascii") == (HERE/"candidate.sha256").read_bytes()
    assert unseen.encode("ascii") == (HERE/"unseen.sha256").read_bytes()
    return dict(current=current, new=blind, earlier=previous.inputs())


def plan(t):
    rng = Random(77132051)
    jobs = []
    for i,key in enumerate(ALL):
        seed = (8_174_591,91_124_009)[t-1]+i
        for n in SIZES:
            order = []
            for _ in range(3):
                turn = list(METHODS)
                rng.shuffle(turn)
                order.extend(turn)
            jobs.append((key,n,seed,order if t==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if t==1 else jobs[::-1]


def reference(k,n,seed):
    path=program(k)
    ns={"__name__":"isolated","__file__":str(path)}
    exec(compile(path.read_bytes(),str(path),"exec"),ns)
    answer=result(ns["solve"](seed,n))
    assert answer == result(ns["control"](seed,n)),(k,n,seed)
    return answer


def child(cmd):
    process=run(cmd,stdout=PIPE,stderr=PIPE)
    if process.returncode or process.stderr:
        raise RuntimeError((cmd,process.returncode,process.stderr))
    return process.stdout


def build(tmp,k):
    file=tmp/(k+".c")
    code=c.translate(program(k).read_text(encoding="ascii")).encode("ascii")
    file.write_bytes(code)
    for method in ("checked","fast"):
        flags=(*CFLAGS,"-DCHECKED") if method=="checked" else CFLAGS
        assert child(["cc",*flags,str(file),"-o",str(tmp/(k+"-"+method))])==b""
    return digest(file)


def diagnostic(exe,k,n,seed,answer):
    raw=child([str(exe),"--report",str(program(k)),"solve",str(seed),str(n)])
    first,sep,rest=raw.partition(b"\n")
    assert sep and rest==(repr(answer)+"\n").encode("ascii")
    parts=list(map(int,first.split()))
    assert len(parts)==5 and min(parts)>=0 and sum(parts[:4])==n and parts[4]<=32
    return parts


def observe(tmp,engine,exe,k,n,seed,answer,method,number):
    path=program(k)
    inputs=[str(seed),str(n)]
    parts=None
    if method=="build":
        # No pre-generated code is used for this observation. Start with the
        # original file and distinct, nonexistent C and executable paths.
        src=tmp/f"fresh-{number}.c"
        out=tmp/f"fresh-{number}"
        assert not src.exists() and not out.exists()
        translation=[sys.executable,"-IBS","-bb",str(HERE/"cc_loop.py"),str(path)]
        compilation=["cc",*CFLAGS,str(src),"-o",str(out)]
        cmd=[str(out),*inputs]
        begin=perf_counter_ns()
        src.write_bytes(child(translation))
        translated=perf_counter_ns()
        status=child(compilation)
        compiled=perf_counter_ns()
        raw=child(cmd)
        end=perf_counter_ns()
        assert status==b"" and digest(src)==digest(tmp/(k+".c"))
        parts=[translated-begin,compiled-translated,end-compiled]
        assert min(parts)>0
        src.unlink()
        out.unlink()
    else:
        if method in previous.METHODS:
            cmd=[sys.executable,"-IBS","-bb",str(HERE.parent/"request.py"),
                 str(path),method,str(tmp/method),str(engine),*inputs]
        elif method=="looprun":
            cmd=[str(exe),str(path),"solve",*inputs]
        else:
            assert method in ("checked","fast")
            cmd=[str(tmp/(k+"-"+method)),*inputs]
        begin=perf_counter_ns()
        raw=child(cmd)
        end=perf_counter_ns()
    duration=end-begin
    assert duration>0
    if method in previous.METHODS:
        first,sep,raw=raw.partition(b"\n")
        setup,call=map(int,first.split())
        assert sep and call>0 and setup+call<=duration
        assert (setup==0 if method in previous.METHODS[:2] else setup>0)
        parts=[setup,call]
    assert raw==(repr(answer)+"\n").encode("ascii"),(k,n,method,raw,answer)
    return [duration,parts]


def collect(turn,engine,exe,destination):
    h=sources()
    cc=child(["cc","--version"]).decode("utf-8").splitlines()[0]
    rust=child(["rustc","-V"]).decode("ascii").strip()
    library="libstepfast."+("dylib" if sys.platform=="darwin" else "so")
    commands,_=pins(engine,(library,"stepfast_native.abi3.so"))
    commands["looprun"]=digest(exe)
    destination.mkdir(parents=True,exist_ok=True)
    file=destination/f"pass-{turn}.jsonl"
    with TemporaryDirectory() as root,file.open("x",encoding="ascii") as stream:
        tmp=Path(root)
        commands["bytecode"]=previous.prepare(tmp)
        def save(row):
            print(json.dumps(row,separators=(",",":")),file=stream,flush=True)
        save(dict(turn=turn,python=platform.python_version(),cc=cc,rust=rust,
                  system=platform.system(),os=platform.mac_ver()[0] or platform.release(),
                  cpu=platform.machine(),binaries=commands,sources=h))
        for k in (ALL if turn==1 else ALL[::-1]):
            save([k,build(tmp,k)])
        print("Prebuilt controls ready",turn,flush=True)
        for j,(k,n,seed,order) in enumerate(plan(turn),1):
            answer=reference(k,n,seed)
            counts=diagnostic(exe,k,n,seed,answer)
            raw=child([str(tmp/(k+"-checked")),str(seed),str(n)])
            assert raw==(repr(answer)+"\n").encode("ascii")
            times=[observe(tmp,engine,exe,k,n,seed,answer,method,j*100+i)
                   for i,method in enumerate(order)]
            save([k,n,seed,answer,counts,order,times])
            print(turn,j,k,n,flush=True)
    return file


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("turn",type=int,choices=(1,2))
    cli.add_argument("engine",type=Path)
    cli.add_argument("executable",type=Path)
    cli.add_argument("destination",type=Path)
    opt=cli.parse_args()
    print(collect(opt.turn,opt.engine.resolve(),opt.executable.resolve(),opt.destination.resolve()))
