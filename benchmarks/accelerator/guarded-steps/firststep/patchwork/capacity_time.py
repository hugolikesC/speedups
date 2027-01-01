"""Paired first-import check on one known rule. Every launch gets a new interpreter."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
import json
import platform
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import disturbances as d
m=d.m
COUNTS=d.COUNTS+("uniform",)


def jobs(turn):
    rng=Random(76912)
    raw=m.inputs(turn)
    seed=next(seed for k,n,seed,_ in m.plan(turn) if (k,n)==("n3","p3"))
    plan=[]
    for count in COUNTS:
        order=[]
        for _ in range(3):
            a=[0,1]
            rng.shuffle(a)
            order.extend(a)
        plan.append((count,order))
    rng.shuffle(plan)
    for count,order in (plan if turn==1 else plan[::-1]):
        if count=="uniform":
            data=raw[count]
        else:
            buf=bytearray(raw["p3"])
            for j in range(count):
                buf[(2*j+1)*len(buf)//(2*count)]^=128
            data=bytes(buf)
        expected=m.reference("n3","p3",seed,data)
        yield [turn,count,seed,m.sha256(data).hexdigest(),list(expected),order if turn==1 else order[::-1]],data


def get_hash():
    with (HERE/"measurements/pass-1.jsonl").open(encoding="ascii") as f:
        return json.loads(next(f))["binaries"]["new"]


def collect(modules,target):
    pins=m.verify_sources()
    fingerprints=[m.m.digest(p/"firststep.abi3.so") for p in modules]
    assert fingerprints[0]==get_hash() and fingerprints[1]!=fingerprints[0]
    records=[dict(python=platform.python_version(),os=platform.mac_ver()[0],cpu=platform.machine(),
                  modules=fingerprints,sources=pins)]
    with TemporaryDirectory() as temp:
        path=Path(temp)/"data"
        for turn in (1,2):
            for job,raw in jobs(turn):
                path.write_bytes(raw)
                times=[m.observe(None,None,modules[i],None,"n3","p3",job[2],path,"new",tuple(job[4]))
                       for i in job[5]]
                records.append(job+[times])
                print(turn,job[1],flush=True)
    with target.open("x",encoding="ascii") as f:
        for row in records:
            print(json.dumps(row,separators=(",",":")),file=f)


def read(path):
    pins=m.verify_sources()
    lines=iter(json.loads(s) for s in path.read_bytes().splitlines())
    h=next(lines)
    assert h["sources"]==pins and h["modules"][0]==get_hash()
    assert len(h["modules"])==2 and len(bytes.fromhex(h["modules"][1]))==32
    stats={}
    for turn in (1,2):
        for job,_ in jobs(turn):
            row=next(lines)
            assert row[:-1]==job and len(row[-1])==6
            vals=[[],[]]
            for i,(elapsed,setup,call) in zip(job[5],row[-1]):
                assert all(type(n)==int and n>0 for n in (elapsed,setup,call))
                assert elapsed>=setup+call
                vals[i].append((setup+call)/1e6)
            stats[turn,job[1]]=tuple(median(seq) for seq in vals)
    assert next(lines,None) is None
    return stats


def table(stats):
    rows=[]
    for count in COUNTS:
        a,b=stats[1,count]
        c,e=stats[2,count]
        rows.append(f"| {count} | {a:.5f} | {b:.5f} | {c:.5f} | {e:.5f} | {a/b:.4f}× | {c/e:.4f}× |")
    return "\n".join(rows)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("collect","verify","show"))
    cli.add_argument("paths",nargs="*",type=Path)
    a=cli.parse_args()
    if a.mode=="collect":
        assert len(a.paths)==3
        collect([p.resolve() for p in a.paths[:2]],a.paths[2])
    else:
        result=table(read(HERE/"capacity-times.jsonl"))
        if a.mode=="verify":
            assert result in (HERE/"CAPACITY.md").read_text()
        print(result,end="")
