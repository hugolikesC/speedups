"""Launch one Packet command or one control per clock reading."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import PIPE,run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCES={"grid":"grid-totals","paired":"lattice-sums"}
OLD="d56ed117d183a69cfb1f72d1ab3469f4e8bda832f40fbff0320c647f50ae23c9"
BLOCKS=3


def inputs(kind):
    # Each invocation imports exactly one study. Their support modules
    # use the same short names and should never be combined on sys.path.
    if kind=="legacy":
        sys.path.insert(0,str(HERE.parent/"combined"))
        from measure import plans
        for (group,key,seed,count,inp,out),_,xs,ys,_ in plans(1):
            if group in ("One","Large"):
                data=b"".join(xs)
                want=b"".join(ys)
                assert sha256(data).hexdigest()==inp and sha256(want).hexdigest()==out
                yield key,count,data,data,want
    else:
        sys.path.insert(0,str(ROOT/SOURCES[kind]/"interface"))
        import time_call
        for tag,_,_,raw,want in time_call.inputs():
            key,n=tag[:2]
            packet=b'["'+kind.encode("ascii")+b'","",'+raw+b']\n'
            yield key,n,raw,packet,(str(want)+"\n").encode("ascii")


def plan(kind,turn):
    rows=list(inputs(kind))
    assert len(rows)==(48 if kind=="legacy" else 72)
    jobs=[]
    rng=Random(9165372)
    for mode in (("old",) if kind=="legacy" else ("empty","prepared")):
        for key,n,raw,packet,want in rows:
            methods=["packet"]
            if kind=="legacy":
                methods.append("original")
            else:
                methods.extend(("lean","python"))
                if kind=="grid":
                    methods.append("columns")
                if kind=="paired" or n<100000:
                    methods.append("loop")
            order=[]
            for _ in range(BLOCKS):
                block=methods.copy()
                rng.shuffle(block)
                order.extend(block)
            meta=[mode,key,n,sha256(packet).hexdigest(),sha256(want).hexdigest()]
            jobs.append((meta,order if turn==1 else order[::-1],raw,packet,want))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def check_cases(kind,binary):
    if kind=="legacy":
        return
    base=ROOT/SOURCES[kind]
    sys.path[:0]=[str(base),str(base/"interface")]
    if kind=="grid":
        from validate import cases
    else:
        from check import sample as cases
    tests=list(cases())
    assert len(tests)==(2452 if kind=="grid" else 14148)
    for i in range(0,len(tests),128):
        data=bytearray()
        want=bytearray()
        for _,_,args,v in tests[i:i+128]:
            data.extend((json.dumps([kind,"",args],separators=(",",":"))+"\n").encode("ascii"))
            want.extend((str(v)+"\n").encode("ascii"))
        proc=run([binary,"-"],input=data,stdout=PIPE,stderr=PIPE,check=True)
        assert proc.stdout==want and not proc.stderr,i
    print("Checked complete packet",kind,len(tests),flush=True)


def measure(args):
    paths={k:str(getattr(args,k).resolve()) for k in ("packet","lean","original")}
    hashes={k:sha256(Path(p).read_bytes()).hexdigest() for k,p in paths.items()}
    assert hashes["original"]==OLD
    kind,turn=args.kind,args.turn
    jobs=plan(kind,turn)
    with TemporaryDirectory() as name:
        base=Path(name)
        if kind!="legacy":
            import time_call
            pycmd=time_call.setup(base)
            labels={"grid":{"python":0,"columns":1,"loop":2},"paired":{"python":1,"loop":0}}[kind]
        with args.dest.open("x",encoding="ascii") as f:
            head=dict(turn=turn,kind=kind,binaries=hashes,python=platform.python_version(),
                      machine=platform.machine(),system=platform.system())
            print(json.dumps(head),file=f)
            count=0
            for meta,order,raw,packet,want in jobs:
                mode,key,n,*_=meta
                values=[]
                for entry in order:
                    if entry in ("packet","original"):
                        cmd,data=[paths[entry],"-"],packet
                    elif entry=="lean":
                        cmd,data=[paths["lean"],kind],raw
                    else:
                        cmd,data=pycmd[mode,key,labels[entry]],raw
                    begin=perf_counter_ns()
                    p=run(cmd,input=data,stdout=PIPE,stderr=PIPE)
                    elapsed=perf_counter_ns()-begin
                    assert p.returncode==0 and not p.stderr and p.stdout==want,(entry,meta,p.stderr)
                    values.append(elapsed)
                    count+=1
                print(json.dumps([meta,values],separators=(",",":")),file=f,flush=True)
        if kind!="legacy":
            assert not any((base/"empty").rglob("*.pyc"))
        print("Verified",kind,turn,count,"launches",flush=True)


def replay(kind,turn):
    lines=(HERE/f"measurements/{kind}-{turn}.jsonl").read_bytes().splitlines()
    head=json.loads(lines[0])
    assert head["turn"]==turn and head["kind"]==kind
    assert head["machine"]=="arm64" and head["system"]=="Darwin"
    assert head["binaries"]["original"]==OLD and set(head["binaries"])=={"packet","original","lean"}
    assert all(len(bytes.fromhex(s))==32 for s in head["binaries"].values())
    assert head["python"].startswith("3.13." if turn==1 else "3.15.")
    data={}
    count=0
    for (meta,order,*_),line in zip(plan(kind,turn),lines[1:],strict=True):
        expected,values=json.loads(line)
        assert expected==meta and len(order)==len(values)
        assert all(type(x) is int and x>0 for x in values)
        k=tuple(meta[:3])
        assert k not in data
        data[k]={name:median(x for x,label in zip(values,order) if label==name) for name in set(order)}
        assert len(values)==len(data[k])*BLOCKS
        count+=len(values)
    return head,data,count


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("kind",choices=(*SOURCES,"legacy"))
    ap.add_argument("packet",type=Path)
    ap.add_argument("--lean",type=Path)
    ap.add_argument("--original",type=Path)
    ap.add_argument("--turn",type=int,choices=(1,2))
    ap.add_argument("--dest",type=Path)
    args=ap.parse_args()
    if args.dest:
        assert args.turn and args.lean and args.original
        measure(args)
    else:
        check_cases(args.kind,str(args.packet.resolve()))
