"""Compare the first answer from a local rule, as a command or inside Python."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
import collect as base
from ccontrol import translate
from stepfast import StepFast

DEV = base.ALL
NEW = tuple(f"f{i}" for i in range(1,11))
ALL = DEV+NEW
GROUPS = {"main":(ALL,(8,1_000_000)),"long":(base.NEW+NEW,(10_000_000,))}
PYTHON = ("ordinary","specialist","fresh","loaded")
METHODS = PYTHON+("stepfast","steprun","checked","compiled")
FILES = ("Cargo.toml","Cargo.lock","main.rs","lib.rs","proof.rs","interpreter.rs",
         "stepfast.py","host.py","trial.py")


def program(k):
    if k in NEW:
        return HERE/"unseen"/(k+".py")
    return base.program(k)


def seed(turn,k):
    return (56_100_047,30_473_869)[turn-1]+ALL.index(k)


def sources():
    current = {k:base.digest(HERE/k) for k in FILES}
    new = {k+".py":base.digest(program(k)) for k in NEW}
    for name,values in [("candidate", current), ("unseen", new)]:
        expected = "".join(f"{v}  {k}\n" for k,v in values.items())
        if (HERE/(name+".sha256")).read_text(encoding="ascii")!=expected:
            raise ValueError(name)
    return {"current":current,"new":new,"earlier":base.sources()}


def plan(group,turn):
    rng = Random(2084361 if group=="main" else 3067951)
    names,sizes = GROUPS[group]
    jobs = []
    for k in names:
        for n in sizes:
            order = []
            for _ in range(3):
                block = list(METHODS)
                rng.shuffle(block)
                order.extend(block)
            jobs.append((k,n,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def reference(k,arg,n):
    if k in DEV:
        return base.reference(k,arg,n)
    file = program(k)
    ns = {"__name__":"rule_file","__file__":str(file)}
    exec(compile(file.read_bytes(),str(file),"exec"),ns)
    initial = ns["initial"](arg)
    base.previous.checked(initial)
    step = ns["step"]
    value = initial
    for _ in range(n):
        value=step(*value)
    base.previous.checked(value)
    alt = ns["control"](initial,n)
    base.previous.checked(alt)
    assert len(value)==len(initial) and alt==value,(k,arg,n)
    return initial,value


def build(work,k):
    src = work/(k+".c")
    code = translate(program(k).read_text(encoding="ascii"))
    src.write_bytes(code.encode("ascii"))
    for mode in ("checked","compiled"):
        args = ["cc",*base.CFLAGS]
        if mode=="checked":
            args.append("-DCHECKED")
        base.capture([*args,str(src),"-o",str(work/(k+"-"+mode))],b"")
    return base.digest(src)


def launch(method,k,arg,n,answer,work,bin_dir,library):
    if method in PYTHON:
        args = [sys.executable,"-IBS","-bb",str(HERE/"host.py"),str(HERE),
                method,str(program(k)),str(arg),str(n),str(library)]
    elif method in ("stepfast","steprun"):
        args = [str(bin_dir/method),str(program(k)),str(arg),str(n)]
    else:
        assert method in ("checked","compiled")
        args = [str(work/(k+"-"+method)),str(arg),str(n)]
    start = perf_counter_ns()
    child = run(args,stdout=PIPE,stderr=PIPE)
    elapsed = perf_counter_ns()-start
    if child.returncode or child.stderr:
        raise RuntimeError((method,k,arg,n,child.returncode,child.stderr))
    out = child.stdout
    inner = None
    if method in PYTHON:
        stamp,sep,out = out.partition(b"\n")
        assert sep and stamp.isdigit()
        inner = int(stamp)
        assert 0<inner<=elapsed
    assert elapsed>0
    if out!=(repr(answer)+"\n").encode("ascii"):
        raise RuntimeError((method,k,arg,n,out,answer))
    return [elapsed,inner]


def record(group,turn,dest,bin_dir,library):
    hashes = sources()
    cc = run(["cc","--version"],check=True,stdout=PIPE).stdout.decode().splitlines()[0]
    rust = run(["rustc","-V"],check=True,stdout=PIPE).stdout.decode().strip()
    command = {k:base.digest(bin_dir/k) for k in ("steprun","stepfast")}
    command["library"] = base.digest(library)
    head = dict(group=group, turn=turn, python=platform.python_version(), cc=cc, rust=rust,
                system=platform.system(), os=platform.mac_ver()[0], cpu=platform.machine(),
                binaries=command, sources=hashes)
    dest.mkdir(parents=True,exist_ok=True)
    path = dest/f"{group}-{turn}.jsonl"
    check = StepFast(library)
    with TemporaryDirectory() as tmp,path.open("x",encoding="ascii") as stream:
        def save(row):
            print(json.dumps(row,separators=(",",":")),file=stream,flush=True)
        work = Path(tmp)
        save(head)
        names,_ = GROUPS[group]
        for k in (names if turn==1 else names[::-1]):
            save([k,build(work,k)])
        print("Programs ready",group,turn,len(names),flush=True)
        for index,(k,n,order) in enumerate(plan(group,turn),1):
            arg = seed(turn,k)
            initial,expected = reference(k,arg,n)
            # Require checked C success before the unchecked run, and measure
            # the independent step accounting outside the command processes.
            launch("checked",k,arg,n,expected,work,bin_dir,library)
            report = check.report(program(k).read_bytes(),arg,n)
            assert report.pop("state")==expected
            durations = [launch(method,k,arg,n,expected,work,bin_dir,library) for method in order]
            save([k,arg,n,initial,expected,report,order,durations])
            print(group,turn,index,k,n,flush=True)
    return path


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("group",choices=GROUPS)
    parser.add_argument("turn",type=int,choices=(1,2))
    parser.add_argument("dest",type=Path)
    parser.add_argument("commands",type=Path)
    parser.add_argument("library",type=Path)
    args = parser.parse_args()
    print(record(args.group,args.turn,args.dest,args.commands.resolve(),args.library.resolve()))
