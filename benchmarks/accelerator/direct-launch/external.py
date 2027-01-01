"""Launch from outside Python. Pair a direct executable with a new module caller."""
from pathlib import Path
from argparse import ArgumentParser
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import platform
import sys
import json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import three as prior
s=prior.s


def order(turn):
    names=[k for k in s.panel(turn) if k.startswith("fs-")]
    rng=Random(715087)
    rng.shuffle(names)
    plan=[]
    for name in names:
        methods=[]
        for _ in range(7):
            pair=["command","python"]
            rng.shuffle(pair)
            methods.extend(pair)
        plan.append((name,methods if turn==1 else methods[::-1]))
    return plan if turn==1 else plan[::-1]


def fingerprints():
    return [s.digest((HERE/script).read_bytes()) for script in ("external.py","outside.py")]


def collect(engine,destination):
    tools=[s.digest((engine/p).read_bytes()) for p in ("firststep","firststep.abi3.so")]
    records=[dict(python=platform.python_version(),os=platform.mac_ver()[0],tools=tools,source=fingerprints())]
    for turn in (1,2):
        hashes,answers=prior.pins(turn)
        assert tools==hashes[::2]
        with TemporaryDirectory() as tmp:
            for filename,data in s.inputs(turn).items():
                (Path(tmp)/filename).write_bytes(data)
            for k,sequence in order(turn):
                command=s.panel(turn,sys.executable,str(engine/"firststep"))[k]
                python=[sys.executable,"-IBS","-bb",str(HERE/"outside.py"),str(engine),*command[1:]]
                times=[]
                for method in sequence:
                    argv=python if method=="python" else command
                    start=perf_counter_ns()
                    result=s.invoke(argv,tmp)
                    elapsed=perf_counter_ns()-start
                    assert result.returncode==0 and not result.stderr,(k,result.stderr)
                    assert [len(result.stdout),s.digest(result.stdout)]==answers[k]
                    times.append(elapsed)
                records.append([turn,k,sequence,answers[k],times])
    with destination.open("x") as file:
        for row in records:
            print(s.encode(row),file=file)


def table():
    it=iter(json.loads(row) for row in (HERE/"external.jsonl").read_bytes().splitlines())
    head=next(it)
    assert head["source"]==fingerprints()
    out=[]
    for turn in (1,2):
        hashes,answers=prior.pins(turn)
        assert head["tools"]==hashes[::2]
        stats={}
        for k,methods in order(turn):
            entry=next(it)
            assert entry[:4]==[turn,k,methods,answers[k]]
            assert len(entry)==5 and len(entry[4])==14 and all(type(x)==int and x>0 for x in entry[4])
            stats[k]=[median(x for key,x in zip(methods,entry[4]) if key==m)/1e6 for m in ("python","command")]
        stats["Total"]=[sum(col) for col in zip(*stats.values())]
        for k in sorted(stats,key=lambda k:(k=="Total",k)):
            a,b=stats[k]
            out.append(f"| {turn} | {k} | {a:.5f} | {b:.5f} | {a/b:.4f}× |")
    assert next(it,None) is None
    return "\n".join(out)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("verify","show","collect"))
    cli.add_argument("paths",type=Path,nargs="*")
    a=cli.parse_args()
    if a.mode=="collect":
        collect(*(p.resolve() for p in a.paths))
    else:
        text=table()
        if a.mode=="verify":
            assert text in (HERE/"THREE.md").read_text()
        print(text,end="")
