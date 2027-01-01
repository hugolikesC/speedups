"""Run trusted frozen simulations. Each trial starts a new command and verifies the tuple."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import schedule as previous

DEV = previous.ALL
NEW = tuple(f"e{i}" for i in range(1,9))
ALL = DEV+NEW
GROUPS = {"main": (ALL,(8,1_000_000)), "long": (NEW,(10_000_000,))}
METHODS = ("ordinary","specialist","native","checked","compiled")
SOURCE = ("Cargo.toml","Cargo.lock","main.rs","compiler.rs","reader.rs",
          "ccontrol.py","collect.py")
CFLAGS = ("-std=c11","-O3")


def seed(turn, name):
    return (20_971_403,62_359_703)[turn-1]+ALL.index(name)


def program(name):
    if name in NEW:
        return HERE/"applications"/(name+".py")
    return previous.program(name)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def sources():
    earlier = previous.pin()
    files = {k: digest(HERE/k) for k in SOURCE}
    apps = {k+".py":digest(program(k)) for k in NEW}
    for hashes,file in ((files,"compiler.sha256"),(apps,"applications.sha256")):
        content = "".join(f"{v}  {k}\n" for k,v in hashes.items())
        if content != (HERE/file).read_text(encoding="ascii"):
            raise ValueError("wrong content for "+file)
    return {"native":files,"new":apps,"previous":earlier}


def plan(group,turn):
    names,sizes = GROUPS[group]
    rng = Random(8429061 if group=="main" else 7575193)
    jobs = []
    for name in names:
        for n in sizes:
            order = []
            for _ in range(3):
                block = list(METHODS)
                rng.shuffle(block)
                order.extend(block)
            jobs.append((name,n,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def reference(name,argument,n):
    path = program(name)
    ns = {"__name__":"rule_file","__file__":str(path)}
    exec(compile(path.read_bytes(),str(path),"exec"),ns)
    start = ns["initial"](argument)
    previous.checked(start)
    step = ns["step"]
    answer = start
    for _ in range(n):
        answer = step(*answer)
    previous.checked(answer)
    assert len(answer)==len(start)
    other = ns["control"](start,n)
    previous.checked(other)
    assert other==answer
    return start,answer


def capture(cmd,expected=None):
    begin = perf_counter_ns()
    child = run(cmd,stdout=PIPE,stderr=PIPE)
    elapsed = perf_counter_ns()-begin
    if child.returncode or child.stderr or (expected is not None and child.stdout!=expected):
        raise RuntimeError((cmd,child.returncode,child.stdout,child.stderr,expected))
    assert elapsed>0
    return elapsed,child.stdout


def prepare(work,name,turn):
    """Count translation and compilation separately from installed C launches."""
    src = work/(name+".c")
    wall = perf_counter_ns()
    _,code = capture([sys.executable,"-IBS","-bb",str(HERE/"ccontrol.py"),str(program(name))])
    src.write_bytes(code)
    translation = perf_counter_ns()-wall
    cost = {}
    runs = METHODS[-2:] if turn==1 else METHODS[-2:][::-1]
    for mode in runs:
        dest = work/(name+"-"+mode)
        args = ["cc",*CFLAGS]
        if mode=="checked":
            args.append("-DCHECKED")
        elapsed,_ = capture([*args,str(src),"-o",str(dest)],b"")
        cost[mode]=elapsed
    return [name,sha256(code).hexdigest(),translation,cost["checked"],cost["compiled"]]


def command(method,exe,work,name,argument,n):
    if method in METHODS[:2]:
        first = [sys.executable,"-IBS","-bb",str(HERE.parent/"control.py"),
                 method,str(program(name))]
    elif method=="native":
        first = [str(exe),str(program(name))]
    elif method in METHODS[-2:]:
        first = [str(work/(name+"-"+method))]
    else:
        raise ValueError(method)
    return first+[str(argument),str(n)]


def record(group,turn,dest,exe):
    hashes = sources()
    cc = run(["cc","--version"],stdout=PIPE,check=True).stdout.decode().splitlines()[0]
    rust = run(["rustc","-V"],stdout=PIPE,check=True).stdout.decode().strip()
    head = dict(group=group,turn=turn,python=platform.python_version(),cc=cc,rust=rust,
                system=platform.system(),os=platform.mac_ver()[0],cpu=platform.machine(),
                native=digest(exe),sources=hashes)
    dest.mkdir(parents=True,exist_ok=True)
    path = dest/f"{group}-{turn}.jsonl"
    with TemporaryDirectory() as temp, path.open("x",encoding="ascii") as out:
        work = Path(temp)
        def save(data):
            print(json.dumps(data,separators=(",",":")),file=out,flush=True)
        save(head)
        names,_ = GROUPS[group]
        for name in (names if turn==1 else names[::-1]):
            save(prepare(work,name,turn))
        print("C builds ready",group,turn,len(names),flush=True)
        for index,(name,n,order) in enumerate(plan(group,turn),1):
            argument = seed(turn,name)
            start,answer = reference(name,argument,n)
            want = (repr(answer)+"\n").encode("ascii")
            # Confirm every evaluated C operation fits before running the
            # unchecked optimized build on this input. This observation is
            # outside the timer series, and provides no saved state.
            capture(command("checked",exe,work,name,argument,n),want)
            times = [capture(command(method,exe,work,name,argument,n),want)[0] for method in order]
            save([name,argument,n,start,answer,order,times])
            print(group,turn,index,name,n,flush=True)
    return path


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("group",choices=GROUPS)
    parser.add_argument("turn",type=int,choices=(1,2))
    parser.add_argument("dest",type=Path)
    parser.add_argument("binary",type=Path)
    options = parser.parse_args()
    print(record(options.group,options.turn,options.dest,options.binary.resolve()))
