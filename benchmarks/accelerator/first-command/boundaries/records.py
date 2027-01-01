"""Verify and record general totals on paired-schedule or grid requests."""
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
from build import FOLDERS, EDGE

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
BLOCKS = 7
CHECKS = {"grid":2452,"paired":14148}


def request(kind,label,job,want,order=()):
    out = dict(Label=label,Want=str(want),Order=order,N=job[0])
    if kind=="grid":
        _,h,rules,c = job
        out.update(H=h,C=c,Rules=[dict(U=u,V=v,W=w) for u,v,w in rules])
    else:
        def line(params):
            a,b,d = params
            return dict(A=a,B=b,D=d)
        _,left,op,right,yes,no = job
        out.update(Left=line(left),Right=line(right),Relation=op,C=yes,Other=no)
    return out


def prepare(kind):
    # The original studies have same-named support modules. Each invocation
    # deals with one operation only so there can be no cross-study imports.
    base = FOLDERS[kind].parent
    sys.path[:0] = [str(base),str(base/"interface")]
    from measure import problems
    if kind=="grid":
        from validate import cases
    else:
        from check import sample as cases
    return cases,problems


def invoke(binary,mode,rows):
    content = b"".join((json.dumps(q,separators=(",",":"))+"\n").encode("ascii") for q in rows)
    proc = run([str(binary.resolve()),mode],input=content,stdout=PIPE,check=True)
    lines = proc.stdout.splitlines()
    assert tuple(json.loads(lines[0]))==NAMES and json.loads(lines[-1])==len(rows)
    return [json.loads(line) for line in lines[1:-1]]


def plan(kind,turn,names,jobs):
    rng = Random(637235)
    tasks = []
    for j,(meta,args,want) in enumerate(jobs):
        order = []
        for _ in range(BLOCKS):
            row = [NAMES.index(k) for k in names]
            rng.shuffle(row)
            order.extend(row)
        if turn==2:
            order.reverse()
        raw = request(kind,f"timing/{j}",args,want,order)
        tasks.append((meta,order,raw))
    rng.shuffle(tasks)
    yield from tasks if turn==1 else tasks[::-1]


def record(kind,binary,dest):
    cases,problems = prepare(kind)
    tests = [request(kind,f"case/{i}",args,want) for i,(_,_,args,want) in enumerate(cases())]
    assert len(tests)==CHECKS[kind]
    jobs=list(problems())
    assert len(jobs)==144
    tests.extend(request(kind,f"job/{i}",args,want) for i,(_,args,want) in enumerate(jobs))
    failures, = invoke(binary,"check",tests)
    assert all(key in NAMES for key in failures)
    names = [k for k in NAMES if k not in failures]
    print("Checked",kind,len(tests),"jobs per candidate. First failures",failures,flush=True)
    if dest is None:
        return
    assert len(names)>=2
    dest.mkdir(parents=True,exist_ok=True)
    for turn in (1,2):
        meta = dict(turn=turn,kind=kind,edge=EDGE,system=platform.system(),machine=platform.machine(),
                    errors=failures,binary=sha256(binary.read_bytes()).hexdigest(),methods=names)
        tasks = list(plan(kind,turn,names,jobs))
        times = invoke(binary,"time",[q for _,_,q in tasks])
        with (dest/f"{kind}-{turn}.jsonl").open("x",encoding="ascii") as out:
            print(json.dumps(meta),file=out)
            for (row,order,_),values in zip(tasks,times,strict=True):
                assert len(values)==len(order) and min(values)>0
                print(json.dumps([row,values],separators=(",",":")),file=out)
        print("Recorded",kind,turn,"calls",sum(map(len,times)),flush=True)


def replay(kind):
    _,problems=prepare(kind)
    jobs=list(problems())
    tables=[]
    headers=[]
    for turn in (1,2):
        lines=(HERE/f"measurements/{kind}-{turn}.jsonl").read_bytes().splitlines()
        head=json.loads(lines[0])
        names=head["methods"]
        assert head["turn"]==turn and head["edge"]==EDGE and head["kind"]==kind
        assert head["system"]=="Darwin" and head["machine"]=="arm64"
        assert names==[k for k in NAMES if k not in head["errors"]]
        assert len(bytes.fromhex(head["binary"]))==32
        table={}
        for (meta,order,_),line in zip(plan(kind,turn,names,jobs),lines[1:],strict=True):
            actual,values=json.loads(line)
            assert meta==actual and len(order)==len(values)
            assert all(type(x) is int and x>0 for x in values)
            table[tuple(meta[:3])]={key:median(t for i,t in zip(order,values) if i==NAMES.index(key))
                                    for key in names}
        assert len(table)==144
        headers.append(head)
        tables.append(table)
    assert headers[0]==dict(headers[1],turn=1)
    return headers[0],tables


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("kind",choices=FOLDERS)
    ap.add_argument("binary",type=Path)
    ap.add_argument("--dest",type=Path)
    args = ap.parse_args()
    record(args.kind,args.binary,args.dest)
