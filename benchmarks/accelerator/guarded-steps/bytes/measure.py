"""Record every first-use observation for ordinary byte-scanning Python functions."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from subprocess import run, PIPE
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import platform
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cc_bytes
import inputs

DEV=tuple(f"i{i}" for i in range(1,13))
NEW=tuple(f"j{i}" for i in range(1,13))
ALL=DEV+NEW
METHODS=("solve","control","automatic","native","checked","fast")
CFLAGS=("-std=c11","-O3")
FILES=("main.rs","jit.rs","scan.rs","tables.rs","build.py","check.py","PLAN.md",
       "cc_bytes.py","request.py","measure.py","inputs.py","data.sha256","examples.sha256")
BASE="../first-process/native/"
PARENT=("compiler.rs","reader.rs","ccontrol.py","hybrid/Cargo.toml","hybrid/Cargo.lock",
        "hybrid/interpreter.rs","hybrid/binding/ordinary/command/lower.rs")


def source(k):
    return HERE/("examples" if k in DEV else "unseen")/(k+".py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pin(root,files):
    return "".join(digest(root/k)+"  "+k+"\n" for k in sorted(files))


def verify_sources():
    receipts={}
    for folder,names,receipt in (
        (HERE/"examples",(k+".py" for k in DEV),"examples.sha256"),
        (HERE/"unseen",(k+".py" for k in NEW),"sealed.sha256"),
        (HERE,(*FILES,*(BASE+k for k in PARENT)),"candidate.sha256")):
        data=pin(folder,names).encode("ascii")
        assert data==(HERE/receipt).read_bytes(),receipt
        receipts[receipt]=sha256(data).hexdigest()
    assert receipts["sealed.sha256"] in (HERE/"PLAN.md").read_text()
    return receipts


def plan(turn):
    rng=Random(377943)
    jobs=[]
    for i,k in enumerate(ALL):
        for name in inputs.SIZES:
            seed=(1_345_593,86_711_799)[turn-1]+i
            order=[]
            for _ in range(3):
                group=list(METHODS)
                rng.shuffle(group)
                order.extend(group)
            jobs.append((k,name,seed,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def valid(value):
    assert type(value) in (int,tuple)
    fields=value if type(value)==tuple else (value,)
    assert 1<=len(fields)<=16
    assert all(type(n)==int and -(1<<63)<=n<1<<63 for n in fields)
    return value


def reference(k,data,seed):
    file=source(k)
    ns={"__file__":str(file),"__name__":"bench"}
    exec(compile(file.read_bytes(),str(file),"exec"),ns)
    result=valid(ns["solve"](data,seed))
    assert result==valid(ns["control"](data,seed)),(k,seed,result)
    return result


def child(cmd):
    p=run(cmd,stdout=PIPE,stderr=PIPE)
    if p.returncode or p.stderr:
        raise RuntimeError((cmd,p.returncode,p.stderr))
    return p.stdout


def c_source(k):
    return cc_bytes.translate(source(k).read_text(encoding="ascii")).encode("ascii")


def make(tmp,k):
    c=tmp/(k+".c")
    c.write_bytes(c_source(k))
    for m in ("checked","fast"):
        flags=(*CFLAGS,"-DCHECKED") if m=="checked" else CFLAGS
        assert child(["cc",*flags,c,"-o",tmp/(k+"-"+m)])==b""
    return digest(c)


def route(name,method):
    if method=="native":
        return name=="native"
    return name in {"direct","native",*(m+str(i) for m in ("table-","sparse-") for i in range(1,9))}


def observe(exe,tmp,k,method,path,seed,answer):
    file=source(k)
    if method in METHODS[:2]:
        cmd=[sys.executable,"-IBS","-bb",HERE/"request.py",file,method,path,str(seed)]
    elif method in METHODS[2:4]:
        flags=["--native"] if method=="native" else []
        cmd=[exe,"--measure",*flags,file,"solve",path,str(seed)]
    else:
        cmd=[tmp/(k+"-"+method),path,str(seed)]
    start=perf_counter_ns()
    raw=child(cmd)
    elapsed=perf_counter_ns()-start
    inner=used=None
    if method in METHODS[:4]:
        first,sep,raw=raw.partition(b"\n")
        used,value=first.decode("ascii").split()
        inner=int(value)
        assert sep and 0<inner<=elapsed
        if method in METHODS[:2]:
            assert used==method
        else:
            assert route(used,method)
    assert elapsed>0 and raw==(repr(answer)+"\n").encode("ascii"),(k,method,raw,answer)
    return [elapsed,inner,used]


def collect(turn,exe,root,out):
    sources=verify_sources()
    data=inputs.verify(root)
    rust=child(["rustc","-V"]).decode("ascii").strip()
    cc=child(["cc","--version"]).decode("utf-8").splitlines()[0]
    out.mkdir(parents=True,exist_ok=True)
    target=out/f"pass-{turn}.jsonl"
    with TemporaryDirectory() as d,target.open("x",encoding="ascii") as stream:
        tmp=Path(d)

        def write(row):
            print(json.dumps(row,separators=(",",":")),file=stream,flush=True)

        write(dict(turn=turn,python=platform.python_version(),cc=cc,rust=rust,
                   system=platform.system(),os=platform.mac_ver()[0] or platform.release(),
                   cpu=platform.machine(),command=digest(exe),sources=sources,data=data))
        for k in (ALL if turn==1 else ALL[::-1]):
            write([k,make(tmp,k)])
        print("Checked and unchecked programs ready",turn,flush=True)
        for i,(k,name,seed,order) in enumerate(plan(turn),1):
            f=root/f"{name}-{turn}.bin"
            answer=reference(k,f.read_bytes(),seed)
            assert child([tmp/(k+"-checked"),f,str(seed)])==(repr(answer)+"\n").encode("ascii")
            row=[observe(exe,tmp,k,method,f,seed,answer) for method in order]
            routes={r[2] for m,r in zip(order,row) if m=="automatic"}
            assert len(routes)==1
            write([k,name,seed,answer,order,row])
            print(turn,i,k,name,*routes,flush=True)
    return target


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    p=ArgumentParser(description=__doc__)
    p.add_argument("pass_number",type=int,choices=(1,2))
    p.add_argument("command",type=Path)
    p.add_argument("inputs",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    print(collect(args.pass_number,args.command.resolve(),args.inputs.resolve(),args.output.resolve()))
