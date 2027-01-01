"""Measure whole-launch time and peak RSS for sparse and dense output."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import Popen
import sys
from tempfile import TemporaryDirectory, TemporaryFile
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
PROGRAMS=("speedfind","writer","original")
LEVELS=(128,512,2048)
BLOCKS=5
N=4096


def plan(turn):
    rng=Random(872303)
    jobs=[]
    for n in LEVELS:
        for group in ("sparse","dense"):
            order=[]
            for _ in range(BLOCKS):
                block=list(PROGRAMS)
                rng.shuffle(block)
                order.extend(block)
            jobs.append((n,group,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def unit(group):
    values=list(range(1,N+1)) if group=="dense" else []
    return json.dumps(values,separators=(",",":")).encode("ascii")


def check(file,n,row):
    assert file.tell()==n*(len(row)+1)+2
    file.seek(0)
    assert file.read(1)==b"["
    tail=row+b","
    # Verify every byte without retaining a second copy of a large answer.
    block=tail*16
    for _ in range(n//16-1):
        assert file.read(len(block))==block
    assert file.read()==tail*15+row+b"]\n"


def run_once(binary,folder,group,n,env):
    row=unit(group)
    command=[str(binary),"terms",*([group]*n)]
    with TemporaryFile() as f:
        start=perf_counter_ns()
        with Popen(command,stdout=f,cwd=folder,env=env) as process:
            child,status,rusage=os.wait4(process.pid,0)
            stop=perf_counter_ns()
            process.returncode=os.waitstatus_to_exitcode(status)
            assert child==process.pid and process.returncode==0
        check(f,n,row)
        rss=rusage.ru_maxrss*(1024 if sys.platform=="linux" else 1)
        assert rss>0 and stop>start
        return stop-start,rss


def record(folder,dest):
    if sys.platform not in ("linux","darwin"):
        raise RuntimeError("use Linux or macOS to collect maximum RSS")
    dest.mkdir(exist_ok=True,parents=True)
    programs={k:(folder/k).resolve() for k in PROGRAMS}
    ids={k:sha256(p.read_bytes()).hexdigest() for k,p in programs.items()}
    env=dict(os.environ,GOMAXPROCS="1")
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/"terms").write_bytes(b"x\n"*N)
        (d/"sparse").write_bytes(b"y")
        (d/"dense").write_bytes(b"x")
        for turn in (1,2):
            with (dest/f"memory-{turn}.jsonl").open("x",encoding="ascii") as file:
                print(json.dumps(dict(turn=turn,binary=ids,terms=N,blocks=BLOCKS,
                    system=platform.system(),cpu=platform.machine(),units=["ns","bytes"])),file=file)
                for n,group,order in plan(turn):
                    data=[run_once(programs[k],d,group,n,env) for k in order]
                    print(json.dumps([n,group,(len(unit(group))+1)*n+2,order,data]),file=file,flush=True)
                    print("Checked",turn,n,group,flush=True)
    assert ids=={k:sha256(p.read_bytes()).hexdigest() for k,p in programs.items()}


def replay(identity):
    output=[]
    for turn in (1,2):
        lines=(HERE/f"measurements/memory-{turn}.jsonl").read_bytes().splitlines()
        head=json.loads(lines[0])
        assert head==dict(turn=turn,binary={k:identity[k] for k in PROGRAMS},terms=N,
                          blocks=BLOCKS,system="Darwin",cpu="arm64",units=["ns","bytes"])
        table={}
        for (n,g,order),line in zip(plan(turn),lines[1:],strict=True):
            count,group,length,keys,samples=json.loads(line)
            assert (count,group,keys)==(n,g,order) and len(samples)==len(order)
            assert length==n*(len(unit(group))+1)+2
            assert all(len(row)==2 and all(type(v) is int and v>0 for v in row) for row in samples)
            table[n,g]={k:[median(r[i] for name,r in zip(order,samples) if name==k)
                           for i in (0,1)] for k in PROGRAMS}
        output.append(table)
    return output


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("bin",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    record(args.bin,args.dest)
