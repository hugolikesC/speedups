"""Measure complete batches with fresh programs on trusted applications."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import launch as single
sys.path.insert(0,str(HERE))
import child
from launch import packed, digest
from speedups.accelerator import Accelerator

NAMES=["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]
COUNTS=(1,8,32)
PACKET="31a1c90333b28a076082d21d91f3a7b63efc9350f57e32d95b6024fa29fbe8b8"
METHODS="BSPDX"


def manifest(folder="new"):
    files=[]
    for name in sorted(NAMES):
        for file in ("README.md","check.py","workload.py" if folder=="new" else "specialist.py"):
            key=f"{name}/{file}"
            files.append(f"{digest((HERE/folder/key).read_bytes())}  {key}\n")
    return digest("".join(files).encode("ascii"))


def lines(items):
    return b"".join(packed(item)+b"\n" for item in items)


def specs():
    for count in COUNTS:
        for offset,name in enumerate(NAMES):
            yield name,count,810641+offset


def order(turn):
    ids=list(range(72))
    Random(640573).shuffle(ids)
    return ids if turn==1 else ids[::-1]


def sequence(i,turn):
    rng=Random(840164+i)
    plan=[]
    for _ in range(5):
        row=list(METHODS)
        rng.shuffle(row)
        plan.extend(row)
    return "".join(plan if turn==1 else plan[::-1])


def prepare(i,spec,expert=True):
    name,count,seed=spec
    app=single.load(HERE/"new"/name/"workload.py")
    jobs=app.generate(seed,count)
    assert type(jobs) is tuple and len(jobs)==count
    raw=lines(jobs)
    assert raw==lines(app.generate(seed,count))
    kinds=[job[0] for job in jobs]
    for j in range(count-7):
        assert set(kinds[j:j+8])==set(single.FAMILIES),(name,j)
    assert all((kind in ("sum","ranges"))==bool(expr) for kind,expr,data in jobs)
    expected=tuple(app.direct(*job) for job in jobs)
    answer=lines(expected)
    runner=Accelerator(verify=True)
    assert answer==lines(child.calculate(runner,*job) for job in jobs),spec
    if expert:
        x=single.load(HERE/"specialists"/name/"specialist.py")
        result=x.solve(jobs)
        assert type(result) is tuple and lines(result)==answer,spec
    assert lines(jobs)==raw
    rec=dict(id=i,name=name,count=count,seed=seed,length=len(raw),kinds=kinds,
             data=digest(raw),result=digest(answer))
    return rec,raw,answer,jobs


def verify(program):
    assert manifest()==(HERE/"RESERVED.txt").read_text().strip()
    assert digest(program.read_bytes())==PACKET
    for i,spec in enumerate(specs()):
        _,raw,want,_=prepare(i,spec,False)
        p=subprocess.run([program,"-"],input=raw,capture_output=True,timeout=30)
        assert (p.returncode,p.stderr,p.stdout)==(0,b"",want),(spec,p.stderr[:200])
    print("All 72 batches match both Python reference calculations")


def timed(cmds,answer,i,method):
    t=perf_counter_ns()
    procs=[subprocess.run(cmd,capture_output=True,timeout=60) for cmd in cmds]
    elapsed=perf_counter_ns()-t
    for p in procs:
        if p.returncode or p.stderr:
            raise RuntimeError((i,method,p.returncode,p.stderr[:250]))
    if b"".join(p.stdout for p in procs)!=answer:
        raise RuntimeError((i,method,"wrong output"))
    assert elapsed>0
    return elapsed


def measure(turn,binary,first,python,dest):
    key=manifest()
    assert key==(HERE/"RESERVED.txt").read_text().strip()
    def builds():
        return dict(packet=digest(binary.read_bytes()),first=digest(first.read_bytes()))
    files=builds()
    assert files==dict(packet=PACKET,first=single.KEY)
    meta=dict(turn=turn,fingerprint=key,specialists=manifest("specialists"),
              runtime=single.runtime(python),files=files)
    tests=list(specs())
    with TemporaryDirectory() as tmp,dest.open("xb") as f:
        root=Path(tmp)
        path=root/"batch.jsonl"
        f.write(packed(meta)+b"\n")
        for rank,i in enumerate(order(turn),1):
            spec=tests[i]
            name=spec[0]
            record,raw,answer,jobs=prepare(i,spec)
            path.write_bytes(raw)
            individual=[]
            for number,(kind,expr,data) in enumerate(jobs):
                case=root/f"single-{number}.json"
                case.write_bytes(packed(data))
                individual.append([first,kind,*([expr] if expr else []),case])
            commands={"S":individual,"B":[[binary,path]]}
            for method in "PDX":
                src=HERE/"specialists"/name/"specialist.py" if method=="X" else HERE/"new"/name/"workload.py"
                commands[method]=[[python,"-I","-B",HERE/"child.py",method,src,path]]
            seq=sequence(i,turn)
            ns=[timed(commands[m],answer,i,m) for m in seq]
            assert path.read_bytes()==raw
            f.write(packed(dict(job=record,sequence=seq,ns=ns))+b"\n")
            f.flush()
            print(rank,i,*spec[:2],flush=True)
    assert builds()==files


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("--turn",type=int,choices=(1,2))
    p.add_argument("--first",type=Path)
    p.add_argument("--python",type=Path)
    p.add_argument("--dest",type=Path)
    a=p.parse_args()
    if a.turn is None:
        verify(a.binary.absolute())
    else:
        measure(a.turn,a.binary.absolute(),a.first.absolute(),a.python.absolute(),a.dest)
