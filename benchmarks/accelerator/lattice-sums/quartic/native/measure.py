"""Check, measure and replay the native polynomial candidates."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run, PIPE
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from corpus import NAMES, GROUPS, SHAPES, request, cases, jobs

BLOCKS = 7


def invoke(binary,mode,requests):
    body = b"".join((json.dumps(raw,separators=(",",":"))+"\n").encode("ascii") for raw in requests)
    proc = run([str(binary.resolve()),mode],input=body,stdout=PIPE,check=True)
    lines = proc.stdout.splitlines()
    assert tuple(json.loads(lines[0]))==NAMES
    assert json.loads(lines[-1])==len(requests)
    return [json.loads(line) for line in lines[1:-1]]


def verify(binary):
    rows = [request(f"{group}/{i}",args,want) for i,(group,args,want) in enumerate(cases())]
    assert len(rows)==779
    for i,(_,args,want) in enumerate(jobs()):
        rows.append(request(f"job/{i}",args,want))
    assert len(rows)==971
    errors, = invoke(binary,"check",rows)
    assert all(k in NAMES for k in errors)
    return errors


def plan(turn,names):
    rng = Random(621667)
    tasks = []
    for j,(meta,args,want) in enumerate(jobs()):
        order = []
        for _ in range(BLOCKS):
            row = [NAMES.index(k) for k in names]
            rng.shuffle(row)
            order.extend(row)
        if turn==2:
            order.reverse()
        tasks.append((meta,order,request(f"timing/{j}",args,want,order)))
    rng.shuffle(tasks)
    yield from tasks if turn==1 else tasks[::-1]


def record(binary,turn,dest):
    errors = verify(binary)
    names = [k for k in NAMES if k not in errors]
    print("Verified",len(names),"methods, excluded",errors,flush=True)
    assert len(names)>1
    meta = dict(turn=turn,system=platform.system(),machine=platform.machine(),errors=errors,
                binary=sha256(binary.read_bytes()).hexdigest(),methods=names)
    todo = list(plan(turn,names))
    times = invoke(binary,"time",[q for _,_,q in todo])
    with dest.open("x",encoding="ascii") as out:
        print(json.dumps(meta),file=out)
        for (row,order,_),values in zip(todo,times,strict=True):
            assert len(values)==len(order) and min(values)>0
            print(json.dumps([row,values],separators=(",",":")),file=out)
    print("Recorded pass",turn,"calls",sum(map(len,times)))


def replay(turn):
    lines = (HERE/"measurements"/f"go-{turn}.jsonl").read_bytes().splitlines()
    head = json.loads(lines[0])
    names = head["methods"]
    assert head["turn"]==turn and head["system"]=="Darwin" and head["machine"]=="arm64"
    assert names==[k for k in NAMES if k not in head["errors"]]
    assert len(bytes.fromhex(head["binary"]))==32
    rows = {}
    for (meta,order,_),line in zip(plan(turn,names),lines[1:],strict=True):
        actual,values = json.loads(line)
        assert meta==actual and len(order)==len(values)
        assert all(type(v) is int and v>0 for v in values)
        rows[tuple(meta[:3])] = {key:median(x for i,x in zip(order,values) if i==NAMES.index(key))
                                for key in names}
    assert len(rows)==192
    return head,rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("binary",type=Path)
    ap.add_argument("--turn",type=int,choices=(1,2))
    ap.add_argument("--dest",type=Path)
    opts = ap.parse_args()
    if opts.turn:
        if opts.dest is None:
            ap.error("--dest is required for recording new times")
        record(opts.binary,opts.turn,opts.dest)
    else:
        print("Checked 971 jobs per candidate. First failures",verify(opts.binary))
