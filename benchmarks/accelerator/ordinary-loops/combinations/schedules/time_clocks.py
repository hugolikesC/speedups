"""Compare unshifted counts with the bounded cycle prototype and time real wrappers."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
import platform
from random import Random
import runpy
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_clocks import NAMES, accelerate, equal, loop_method
from prototype import count

GROUPS = ("short", "long", "wrapper")
VERSIONS = ("313","315")


def digests():
    root = HERE.parents[4]
    files = [HERE / "prototype.py", root / "speedups" / "_clock_totals.py",
             root / "speedups" / "rounded.py", HERE.parent / "candidate.sha256"]
    return {p.name:sha256(p.read_bytes()).hexdigest() for p in files}


def jobs(turn):
    rng = Random(4190123)
    result = []
    for group in GROUPS:
        for key in NAMES:
            order = []
            for _ in range(3):
                block = [0] if group == "wrapper" else [0,1]
                rng.shuffle(block)
                order.extend(block)
            result.append((group,key,order if turn == 1 else order[::-1]))
    rng.shuffle(result)
    return result if turn == 1 else result[::-1]


def task(group,key,turn):
    i = NAMES.index(key)
    if group == "wrapper":
        path = HERE / "examples" / key / "examples.py"
        app = runpy.run_path(str(path))
        large = [q for q in app["examples"]() if q[0] > 10**11]
        *args, want = large[turn-1]
        fn = app["total"]
        assert loop_method(fn,*args) == "clocks"
        assert accelerate(fn)(*args) == want == equal(*args,True)
        return [group,key,args,str(want),sha256(path.read_bytes()).hexdigest()], fn
    n = 10**15 - (113*i+7)*turn
    if group == "short":
        a = 1+(5*i+turn)%9
        b = 1+(7*i+turn)%11
        m = 2+(i*turn)%7
    else:
        a = 83+3*i+turn
        b = a+1+turn
        while gcd(a,b) > 1:
            b += 1
        m = (199999-13*i)//(a+b)
        assert 199000 <= m*(a+b) <= 200000
    params = [n,a,b,m]
    want = equal(*params,0,0,True)
    assert want == count(*params) == equal(*params,0,0,False)
    return [group,key,params,str(want),None],None


def record(turn, file):
    with file.open("x", encoding="ascii") as out:
        header = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                      cpu=platform.machine(), sources=digests())
        print(json.dumps(header,separators=(",",":")),file=out)
        for group,key,order in jobs(turn):
            tag,fn = task(group,key,turn)
            args = tuple(tag[2])
            new_args = args + (0,0,False)
            times = []
            for k in order:
                if fn is not None:
                    start = perf_counter_ns()
                    answer = accelerate(fn)(*args)
                elif k == 0:
                    start = perf_counter_ns()
                    answer = count(*args)
                else:
                    start = perf_counter_ns()
                    answer = equal(*new_args)
                elapsed = perf_counter_ns()-start
                assert elapsed > 0 and type(answer) is int and str(answer) == tag[3]
                times.append(elapsed)
            print(json.dumps([tag,times],separators=(",",":")),file=out)
    print("Recorded",file.name,flush=True)


def reports():
    sizes = {}
    results = {}
    for turn in (1,2):
        expected = {(g,k):task(g,k,turn)[0] for g,k,_ in jobs(turn)}
        for v in VERSIONS:
            file = HERE / "measurements" / f"ticks-{v}-{turn}.jsonl"
            lines = file.read_bytes().splitlines()
            h = json.loads(lines[0])
            assert h["turn"] == turn and h["python"].startswith("3."+v[1:]+".")
            assert h["system"] == "Darwin" and h["cpu"] == "arm64" and h["sources"] == digests()
            assert len(lines) == 73 and sizes.setdefault(v,h["python"]) == h["python"]
            for line, (g,k,order) in zip(lines[1:], jobs(turn), strict=True):
                tag,times = json.loads(line)
                assert tag == expected[g,k]
                assert len(times) == len(order) and all(type(t) is int and t>0 for t in times)
                values = [median(t for t,j in zip(times,order) if j == method) for method in sorted(set(order))]
                results.setdefault((g,v,turn),{})[k] = values
    return sizes,results


def tables(sizes, results):
    out = ["# Repeating schedules at two cycle lengths", "",
           "Both arithmetic paths count nearly one quadrillion seconds. Short and long refer to the common "
           "cycle of the two labels. Each row sums 24 three-sample medians in milliseconds. The prototype "
           "visits intervals of the slower display. A gain requires a ratio of at least 1.10 before rounding "
           "on both passes. Wins, ties and losses compare the new calculation to that prototype.", "",
           "| Python | Cycle | Pass | Prototype ms | New ms | Ratio | Gain | W/T/L | Minimum |",
           "| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |"]
    for v in VERSIONS:
        for g in ("short","long"):
            batches = [results[g,v,t] for t in (1,2)]
            totals = [tuple(map(sum,zip(*b.values()))) for b in batches]
            gain = "Yes" if all(10*x >= 11*y for x,y in totals) else "No"
            for turn, (batch,(x,y)) in enumerate(zip(batches,totals),1):
                wins = sum(a>b for a,b in batch.values())
                ties = sum(a==b for a,b in batch.values())
                worst,key = min((a/b,k) for k,(a,b) in batch.items())
                out.append(f"| {sizes[v]} | {g} | {turn} | {x/1e6:.5f} | {y/1e6:.5f} | {x/y:.4f}× "
                           f"| {gain} | {wins}/{ties}/{24-wins-ties} | {worst:.4f}× ({key}) |")
    out.extend(["", "## First call on large supplied examples", "",
                "These calls build a fresh wrapper with imports ready. They include finding the function, "
                "checking the inputs and returning an answer. Times are microseconds. The two passes use "
                "the first and second cases over 100 billion positions in each example file. Each column "
                "reports the distribution of per-job medians. No literal loop was timed on these inputs.", "",
                "| Python | Pass | Fastest | Median | Slowest | Total |",
                "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for v in VERSIONS:
        for t in (1,2):
            values = [x[0]/1000 for x in results["wrapper",v,t].values()]
            out.append(f"| {sizes[v]} | {t} | {min(values):.2f} | {median(values):.2f} | "
                       f"{max(values):.2f} | {sum(values):.2f} |")
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("record","write","verify"))
    p.add_argument("--turn",type=int,choices=(1,2))
    p.add_argument("--dest",type=Path)
    args = p.parse_args()
    if args.action == "record":
        if not args.turn or not args.dest:
            p.error("record needs --turn and --dest")
        args.dest.mkdir(parents=True,exist_ok=True)
        v = f"{sys.version_info.major}{sys.version_info.minor}"
        record(args.turn,args.dest/f"ticks-{v}-{args.turn}.jsonl")
    else:
        text = tables(*reports())
        file = HERE / "TABLES.md"
        if args.action == "write":
            file.write_text(text,encoding="utf-8")
        else:
            assert text == file.read_text(encoding="utf-8")
        print("Verified 1,152 arithmetic samples and 288 fresh large calls")
