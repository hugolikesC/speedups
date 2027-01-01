"""Transfer a previously selected 40-change case and a 64-change counterexample to all N functions."""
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
import capacity_time as a
m=a.m


def plan(turn):
    raw=m.inputs(turn)["p3"]
    rng=Random(8391)
    jobs=[]
    for n in (40,64):
        buf=bytearray(raw)
        for j in range(n):
            buf[(2*j+1)*len(buf)//(2*n)]^=128
        data=bytes(buf)
        for k in m.N:
            seed=next(seed for code,name,seed,_ in m.plan(turn) if (code,name)==(k,"p3"))
            order=[]
            for _ in range(3):
                pair=[0,1]
                rng.shuffle(pair)
                order+=pair
            jobs.append((k,n,seed,data,order))
    rng.shuffle(jobs)
    for k,n,seed,data,order in (jobs if turn==1 else jobs[::-1]):
        answer=m.reference(k,"p3",seed,data)
        yield [turn,k,n,seed,m.sha256(data).hexdigest(),answer,order if turn==1 else order[::-1]],data


def tools():
    with (HERE/"policy-times.jsonl").open() as f:
        hashes=json.loads(next(f))["modules"]
    assert hashes[0]==a.get_hash()
    return hashes


def collect(current,trial,path):
    folders=[current,trial]
    assert [m.m.digest(f/"firststep.abi3.so") for f in folders]==tools()
    rows=[dict(python=platform.python_version(),os=platform.mac_ver()[0],modules=tools(),sources=m.verify_sources())]
    with TemporaryDirectory() as d:
        input_path=Path(d)/"input.bin"
        for turn in (1,2):
            for meta,data in plan(turn):
                input_path.write_bytes(data)
                measurements=[m.observe(None,None,folders[idx],None,meta[1],"p3",meta[3],input_path,"new",meta[5])
                              for idx in meta[6]]
                rows.append(meta+[measurements])
                print(turn,meta[1],meta[2],flush=True)
    with path.open("x") as log:
        for entry in rows:
            print(json.dumps(entry,separators=(",",":")),file=log)


def report(path):
    it=iter(json.loads(row) for row in path.read_bytes().splitlines())
    h=next(it)
    assert h["modules"]==tools() and h["sources"]==m.verify_sources()
    stats={}
    for t in (1,2):
        for meta,_ in plan(t):
            row=next(it)
            assert row[:-1]==json.loads(json.dumps(meta)) and len(row[-1])==6
            samples=[[],[]]
            for i,(clock,setup,call) in zip(meta[6],row[-1]):
                assert 0<setup<setup+call<=clock
                samples[i].append((setup+call)/1e6)
            stats[t,meta[1],meta[2]]=tuple(median(vals) for vals in samples)
    assert next(it,None) is None
    out=[]
    for n in (40,64):
        for group,keys in (("All twelve",m.N),("Other eleven",[k for k in m.N if k!="n3"]),*((k,[k]) for k in m.N)):
            values=[sum(stats[t,k,n][idx] for k in keys) for t in (1,2) for idx in (0,1)]
            x,y,z,w=values
            wins=sum(all(stats[t,k,n][0]>stats[t,k,n][1] for t in (1,2)) for k in keys)
            out.append(f"| {n} | {group} | {x:.5f} | {y:.5f} | {z:.5f} | {w:.5f} | {x/y:.4f}× | {z/w:.4f}× | {wins} |")
    return "\n".join(out)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("collect","verify","show"))
    cli.add_argument("paths",type=Path,nargs="*")
    args=cli.parse_args()
    if args.mode=="collect":
        collect(*(x.resolve() for x in args.paths))
    else:
        result=report(HERE/"fragmented.jsonl")
        if args.mode=="verify":
            assert result in (HERE/"CAPACITY.md").read_text()
        print(result,end="")
