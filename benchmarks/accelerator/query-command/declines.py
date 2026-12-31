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
    snapshot=cases.transfer.prepare()
    for i,spec in enumerate(launch.specs()):
        meta,raw,out,src,_=launch.inputs(i,spec,snapshot)
        yield dict(id=i,source=src,tables=json.loads(raw),answer=out.decode("ascii").strip(),
                   order=cases.ALL)


def record(binary,dest):
    assert cases.confirm.seal(HERE/"new")==(HERE/"RESERVED.txt").read_text().strip()
    jobs=list(probes())
    assert len(jobs)==100
    assert cases.digest(binary.read_bytes())==screen.read(screen.DEVELOPMENT)[0]["binary"]
    _,lines=screen.verify(binary,jobs)
    assert len(lines)==100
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
    assert len(rows)==100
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
    print("Verified 100 final jobs across all 24 solvers and recorded declines")
