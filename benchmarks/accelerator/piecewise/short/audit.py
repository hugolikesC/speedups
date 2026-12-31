"""Compare short, valid, already decoded sums with the 0.28.0 arithmetic kernel."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]))
sys.path.insert(0,str(HERE.parent))
from speedups.piecewise import _at, _solve
from speedups._conditional import read
import model
import check

METHODS=[*model.NAMES,"Kernel","Loop"]
SIZES=(1,2,4,8,16)
GROUPS=("typed","text")
M=HERE/"measurements"


def load(path):
    spec=spec_from_file_location("short_"+path.parent.name,path)
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def functions():
    result={k:load(HERE/"python"/k/"candidate.py").solve for k in model.NAMES}
    result["Kernel"]=_solve
    result["Loop"]=lambda n,tree:sum(_at(tree,i) for i in range(n))
    return result


def specs():
    for kind in GROUPS:
        for n in SIZES:
            for i,k in enumerate(model.NAMES):
                yield kind,k,n,814953+i


def inputs(spec):
    kind,name,n,seed=spec
    if kind=="typed":
        app=model.load("applications",name)
        value=app.generate(seed,n)
        assert value[0]==n
        expr=value[1]
        direct=app.direct(*value)
    else:
        app=load(HERE.parents[1]/"conditional-sums"/"new"/name/"workload.py")
        params=app.generate(seed,n)
        length,expr=read(app.SOURCE,params)
        assert length==n
        direct=app.direct(params)
    model.validate(n,expr)
    assert model.oracle(n,expr)==direct
    return expr,direct


def digest(expr,expected):
    return sha256(repr((expr,expected)).encode("ascii")).hexdigest()


def preflight():
    solvers=functions()
    count=0
    def compare(n,e,want):
        nonlocal count
        for k,fn in solvers.items():
            value=fn(n,e)
            assert type(value) is int and value==want,(k,n,e,want,value)
        count+=1
    for i,(_,e) in enumerate(check.synthetic()):
        n=i%17
        compare(n,e,model.oracle(n,e))
    for name in model.NAMES:
        for _,n,e,_ in model.load("challenges",name).cases():
            for length in (0,1,2,8,16):
                compare(length,e,model.oracle(length,e))
    for spec in specs():
        expr,want=inputs(spec)
        compare(spec[2],expr,want)
    assert count==1776
    print("Checked",count,"problems against every method")


def order(turn):
    jobs=list(range(240))
    Random(651177).shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def plan(i,turn):
    rng=Random(719336+i)
    steps=[]
    for _ in range(5):
        row=METHODS.copy()
        rng.shuffle(row)
        steps.extend(row)
    return steps if turn==1 else steps[::-1]


def collect(turn,dest):
    methods=functions()
    jobs=list(specs())
    with dest.open("x",encoding="ascii") as out:
        meta=dict(turn=turn,python=platform.python_version(),system=platform.system(),machine=platform.machine())
        print(json.dumps(meta),file=out)
        for i in order(turn):
            spec=jobs[i]
            n=spec[2]
            expr,want=inputs(spec)
            ns=[]
            for m in plan(i,turn):
                fn=methods[m]
                start=perf_counter_ns()
                value=fn(n,expr)
                elapsed=perf_counter_ns()-start
                assert type(value) is int and value==want and elapsed>0,(i,m)
                ns.append(elapsed)
            print(json.dumps([i,spec,digest(expr,want),ns],separators=(",",":")),file=out)


def audit(turn,full=False):
    lines=(M/f"short-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==241
    meta=json.loads(lines[0])
    assert meta["system"]=="Darwin" and meta["machine"]=="arm64" and meta["turn"]==turn
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    jobs=list(specs())
    data={}
    for index,line in zip(order(turn),lines[1:]):
        i,spec,key,times=json.loads(line)
        assert i==index and i not in data and tuple(spec)==jobs[i]
        seq=plan(i,turn)
        assert len(seq)==len(times)==130 and len(bytes.fromhex(key))==32
        assert all(type(t) is int and t>0 for t in times)
        if full:
            assert digest(*inputs(spec))==key
        data[i]=(spec,key,{k:median(t for m,t in zip(seq,times) if m==k) for k in METHODS})
    return [data[i] for i in range(240)]


def report(full=False):
    passes=[audit(1,full),audit(2)]
    for i,(x,y) in enumerate(zip(*passes)):
        assert x[:2]==y[:2] and plan(i,1)==plan(i,2)[::-1]
    def times(rows,kind,n=None):
        return [t for (g,k,size,seed),_,t in rows if g==kind and (n is None or n==size)]
    def total(batch,k):
        return sum(v[k] for v in batch)
    def rank(n=None):
        group=times(passes[0],"typed",n)
        return sorted(model.NAMES,key=lambda k:(total(group,k),k))
    winner=rank()[0]
    def stats(batch,k):
        ratios=[v["Kernel"]/v[k] for v in batch]
        wins=sum(v>1 for v in ratios)
        ties=ratios.count(1)
        return total(batch,"Kernel")/total(batch,k),wins,ties,len(batch)-wins-ties,min(ratios),max(ratios)
    def ratios(k):
        return " and ".join(f'{stats(times(rows,"text"),k)[0]:.3f}×' for rows in passes)
    lines=["# Short integer totals with the tree already available","",
        "[Method](README.md) · [First pass](measurements/short-1.jsonl) · [Second pass](measurements/short-2.jsonl)","",
        f'The first pass on typed applications selected [{winner}](python/{winner}/README.md) by the sum of job medians. '
        f'On the other family the 0.28.0 kernel took {ratios(winner)} as long as this single choice. '
        f'Against a direct tree interpreter the kernel took {ratios("Loop")} as long. '
        'Results for applications originating in source text start after reading and validating the expression. '
        'The application families were already public. They are a transfer test on different inputs, not an unseen corpus.',"",
        "All 62,400 calls returned the expected integer. Each pass has 240 jobs with 26 methods per job and five shuffled blocks. "
        "CPython 3.13 and 3.15 ran on one Apple Silicon Mac. The second pass reversed both orders. "
        "No new default was selected from these times. The caller has already provided a valid tree. This test excludes startup, "
        "imports, validation, parsing, data generation and answer checks.","",
        "## One method or a different choice for each length?","",
        "The length-specific choice also uses only the first pass on typed applications. "
        "Every ratio divides the sum of original kernel medians by the sum of candidate medians on the same jobs. "
        "A ratio greater than one favors the candidate. Each row covers 24 problems.","",
        "| Pass | Family | Length | Choice | Method | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(passes,1):
        for kind in GROUPS:
            for n in SIZES:
                batch=times(rows,kind,n)
                for label,key in (("Overall",winner),("By length",rank(n)[0]),("Literal","Loop")):
                    r,w,t,l,lo,hi=stats(batch,key)
                    lines.append(f"| {turn} | {kind} | {n} | {label} | {key} | {r:.3f}× | {w} | {t} | {l} | {lo:.3f}× | {hi:.3f}× |")
    lines.extend(["","## Total microseconds across 120 jobs per family","",
                  "| Method | Typed first | Typed second | Text first | Text second |",
                  "| --- | ---: | ---: | ---: | ---: |"])
    for k in rank()+["Loop","Kernel"]:
        values=[f"{total(times(rows,kind),k)/1000:.3f}" for kind in GROUPS for rows in passes]
        label=f"[{k}](python/{k}/README.md)" if k in model.NAMES else k
        lines.append(f"| {label} | "+" | ".join(values)+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("check","measure","report","verify"))
    p.add_argument("--inputs",action="store_true")
    p.add_argument("--turn",type=int,choices=(1,2))
    p.add_argument("--dest",type=Path)
    a=p.parse_args()
    if a.mode=="check":
        preflight()
    elif a.mode=="measure":
        collect(a.turn,a.dest)
    elif a.mode=="verify":
        assert report(a.inputs).encode()==(HERE/"RESULTS.md").read_bytes()
        print("Verified 62,400 short totals")
    else:
        print(report(),end="")
