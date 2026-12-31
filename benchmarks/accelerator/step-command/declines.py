"""Independently record which checked arithmetic paths declined each final job."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import launch
from launch import cases
sys.path.insert(0,str(HERE))
import screen


def probes():
    for i,spec in enumerate(launch.specs()):
        meta,raw,out,src,_=launch.inputs(i,spec)
        state,steps,ticks=json.loads(raw)
        yield dict(id=i,label=str(i),state=state,schedule=steps,ticks=ticks,
                   answer=[str(v) for v in json.loads(out)],order=cases.ALL)


def record(binary,dest):
    assert launch.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    jobs=list(probes())
    assert len(jobs)==192
    assert cases.digest(binary.read_bytes())==screen.read(screen.DEVELOPMENT)[0]["binary"]
    _,lines=screen.verify(binary,jobs)
    assert len(lines)==192
    data=[]
    for i,(task,line) in enumerate(zip(jobs,lines)):
        reply=json.loads(line)
        assert reply["id"]==i and len(reply["ns"])==24
        data.append(dict(id=i,probe=cases.digest(cases.packed(task)),declined=sorted(reply["declined"])))
    with dest.open("xb") as f:
        for r in data:
            f.write(cases.packed(r)+b"\n")


def read(path,inputs=False):
    rows=[json.loads(line) for line in path.read_bytes().splitlines()]
    assert len(rows)==192
    if inputs:
        assert [cases.digest(cases.packed(j)) for j in probes()]==[r["probe"] for r in rows]
    for i,r in enumerate(rows):
        assert r["id"]==i and len(bytes.fromhex(r["probe"]))==32
        assert set(r["declined"])<=set(cases.TRY)
        assert sorted(set(r["declined"]))==r["declined"]
    return rows


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    record(args.binary.absolute(),args.dest)
    rows=read(args.dest,True)
    print("Verified 192 final jobs across all 24 solvers and recorded declines")
