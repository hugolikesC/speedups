"""FirstStep as a module or a child. Collect or check a 120-observation exploratory comparison."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import platform
import sys
import sysconfig

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import study as s

NAMES=("standard","direct","module")


def schedule(turn):
    rng=Random(527189)
    groups=[]
    for k in s.panel(turn):
        if not k.startswith("fs-"):
            continue
        methods=[]
        for _ in range(5):
            block=list(NAMES)
            rng.shuffle(block)
            methods+=block
        groups.append((k,methods if turn==1 else methods[::-1]))
    rng.shuffle(groups)
    return groups if turn==1 else groups[::-1]


def pins(turn):
    prior=[json.loads(line) for line in (HERE/f"measurements/py315-{turn}.jsonl").read_bytes().splitlines()]
    with (s.PATCH/f"measurements/pass-{turn}.jsonl").open() as f:
        binaries=json.loads(next(f))["binaries"]
    assert prior[0]["tools"]["fs-range"]==binaries["combined"]
    assert prior[0]["sources"]==s.pins()
    assert prior[0]["inputs"]==[s.digest(x) for x in s.inputs(turn).values()]
    return [binaries["combined"],prior[0]["extension"],binaries["new"]],{r[0]:r[2][0] for r in prior[1:]}


def source_hashes():
    return [s.digest((HERE/p).read_bytes()) for p in ("three.py","one.py")]


def collect(direct,engine,output):
    if sys.version_info[:2]!=(3,15):
        raise RuntimeError("use the original CPython 3.15 environment")
    suffix=sysconfig.get_config_var("EXT_SUFFIX")
    actual=[s.digest(f.read_bytes()) for f in (engine/"firststep",direct/("direct_launch"+suffix),engine/"firststep.abi3.so")]
    records=[dict(python=platform.python_version(),os=platform.mac_ver()[0],tools=actual,sources=source_hashes())]
    for t in (1,2):
        wanted,answers=pins(t)
        assert actual==wanted
        with TemporaryDirectory() as temp:
            for filename,data in s.inputs(t).items():
                (Path(temp)/filename).write_bytes(data)
            for k,order in schedule(t):
                cmd=s.panel(t,sys.executable,str(engine/"firststep"))[k]
                times=[]
                for method in order:
                    folder=direct if method=="direct" else engine
                    argv=[sys.executable,"-IBS","-bb",str(HERE/"one.py"),str(folder),method,*cmd]
                    before=perf_counter_ns()
                    r=s.invoke(argv,temp)
                    wall=perf_counter_ns()-before
                    assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr)
                    first,sep,out=r.stdout.partition(b"\n")
                    assert sep and 0<int(first)<wall and [len(out),s.digest(out)]==answers[k]
                    times.append([int(first),wall])
                records.append([t,k,order,answers[k],times])
                print(t,k,flush=True)
    with output.open("x",encoding="ascii") as stream:
        for row in records:
            print(s.encode(row),file=stream)


def report(path):
    rows=iter(json.loads(line) for line in path.read_bytes().splitlines())
    head=next(rows)
    assert head["sources"]==source_hashes()
    results={}
    for t in (1,2):
        tools,answers=pins(t)
        assert head["tools"]==tools
        for k,order in schedule(t):
            row=next(rows)
            assert row[:-1]==[t,k,order,answers[k]] and len(row[-1])==len(order)==15
            for a,b in row[-1]:
                assert type(a)==type(b)==int and 0<a<b
            for column in (0,1):
                for m in NAMES:
                    vals=[times[column] for name,times in zip(order,row[-1]) if name==m]
                    assert len(vals)==5
                    results[t,k,column,m]=median(vals)/1e6
    assert next(rows,None) is None
    lines=[]
    for clock,label in enumerate(("Request","Parent")):
        for t in (1,2):
            keys=[k for k,_ in schedule(t)]
            for k in sorted(keys)+["All four"]:
                jobs=keys if k=="All four" else [k]
                a,b,c=[sum(results[t,name,clock,method] for name in jobs) for method in NAMES]
                lines.append(f"| {label} | {t} | {k} | {a:.5f} | {b:.5f} | {c:.5f} | {a/c:.4f}× | {b/c:.4f}× |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("collect","show","verify"))
    cli.add_argument("paths",type=Path,nargs="*")
    a=cli.parse_args()
    if a.action=="collect":
        collect(*(p.resolve() for p in a.paths))
    else:
        table=report(HERE/"three.jsonl")
        if a.action=="verify":
            assert table in (HERE/"THREE.md").read_text()
        print(table,end="")
