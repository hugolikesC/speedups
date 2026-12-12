#!/usr/bin/env python3
"""Compare Python and local C++ clocks on identical deterministic inputs."""

import argparse
from bisect import bisect_right
import hashlib
import json
from random import Random
from statistics import median
from time import perf_counter_ns

if __package__:
    from .kernel import DIMS,PythonClock
    from .native import NativeClock
    from .examples import period
    from .rotation import ordered_products
else:
    from kernel import DIMS,PythonClock
    from native import NativeClock
    from examples import period
    from rotation import ordered_products


def corpus(bits,quick):
    rng = Random(20261212)
    def row(n):
        return tuple(rng.getrandbits(bits) for _ in range(n))
    n = 64 if quick else 256
    dense = [tuple(row(size) for size in (4,)+DIMS) for _ in range(n)]
    k = 96 if quick else 256
    counts = [(1<<(k-1))|rng.getrandbits(k-1) for _ in range(2 if quick else 4)]
    return dense,row(7),counts


def measure(task,rounds):
    reference = task()
    elapsed = []
    for _ in range(rounds):
        start = perf_counter_ns()
        result = task()
        elapsed.append(perf_counter_ns()-start)
        if reference!=result:
            raise ArithmeticError("Nondeterministic result")
    return reference,median(elapsed)


def run_backend(engine,bits,rounds,inputs):
    rows,initial,counts = inputs
    start = perf_counter_ns()
    clock = engine(bits)
    setup = perf_counter_ns()-start
    data = [clock.compile(s) for s in rows]
    start = perf_counter_ns()
    walk = clock.batch(data*4)
    pack = perf_counter_ns()-start
    cycle = period(clock,["carry","meter","count","carry"])
    start = perf_counter_ns()
    plan = clock.plan(cycle)
    prepare = perf_counter_ns()-start

    def compose():
        a = data[0]
        for b in data[1:]:
            a = clock.compose(a,b)
        return a

    def evaluate():
        state = initial
        for _ in range(4):
            for action in data:
                state = clock.apply(action,state)
        return state

    def batch():
        return walk(initial)

    def binary():
        return tuple(clock.apply(clock.power(cycle,k),initial) for k in counts)

    def compact():
        return tuple(plan.apply(initial,k) for k in counts)

    timings,results = {},{}
    for label,task in (("compose",compose),("apply",evaluate),("batch",batch),("binary",binary),("prepared",compact)):
        value,duration = measure(task,rounds)
        results[label] = clock.coefficients(value) if label=="compose" else value
        timings[label] = duration
    if results["binary"]!=results["prepared"]:
        raise ArithmeticError("Prepared and binary durations disagree")
    if results["apply"]!=results["batch"]:
        raise ArithmeticError("Single-step and batch application disagree")
    return results,timings,setup,prepare,pack


def benchmark(bits,rounds=3,quick=False,python_only=False):
    inputs = corpus(bits,quick)
    rows,_,counts = inputs
    units = {"compose":len(rows)-1,"apply":4*len(rows),"batch":4*len(rows),"binary":len(counts),"prepared":len(counts)}
    report = dict(bits=bits,rounds=rounds,count_bits=counts[0].bit_length(),
                  operations=units,engines={})
    baseline = None
    for name,engine in ([("python",PythonClock)] if python_only else
                        [("python",PythonClock),("native",NativeClock)]):
        values,ns,setup,prep,pack = run_backend(engine,bits,rounds,inputs)
        if baseline is None:
            baseline = values
            raw = json.dumps(values,sort_keys=True,separators=(',',':')).encode()
            report["checksum_sha256"] = hashlib.sha256(raw).hexdigest()
        elif values!=baseline:
            raise ArithmeticError("Native and Python kernels disagree")
        report["engines"][name] = {
            "setup_ms":round(setup/1e6,4),
            "plan_ms":round(prep/1e6,4),
            "pack_ms":round(pack/1e6,4),
            "apply_over_batch":round(ns["apply"]/ns["batch"],3),
            "median_ms":{k:round(v/1e6,6) for k,v in ns.items()},
            "binary_over_prepared":round(ns["binary"]/ns["prepared"],3),
        }
    if not python_only:
        py = report["engines"]["python"]["median_ms"]
        native = report["engines"]["native"]["median_ms"]
        report["python_over_native"] = {k:round(v/native[k],3) for k,v in py.items()}
    report["rotation"] = rotation_benchmark(bits,rounds,quick)
    return report


def rotation_benchmark(bits,rounds,quick):
    """Compose piecewise affine updates by direct iteration and by descent."""
    modulus,step = 524287,200003
    cuts = [0,12345,100000,250003,499001]
    labels = [(3,7),(5,9),(9,13),(11,17),(17,31)]
    mask = (1<<bits)-1
    unit = (1,0)
    n = 8 if quick else 16
    length = 2000 if quick else 16000
    requests = [(i*i*321,length+i*27) for i in range(n)]

    def compose(f,g):
        a,b = f
        c,d = g
        return c*a&mask,(c*b+d)&mask

    def direct():
        out = []
        for x,k in requests:
            acc = unit
            for _ in range(k):
                acc = compose(acc,labels[bisect_right(cuts,x)-1])
                x = (x+step)%modulus
            out.append(acc)
        return out

    def fast():
        return ordered_products(modulus,step,cuts,labels,requests,combine=compose,identity=unit)

    a,d = measure(direct,rounds)
    b,f = measure(fast,rounds)
    if a!=b:
        raise ArithmeticError("Ordered products disagree with direct iteration")
    return {"queries":n,"points":sum(k for _,k in requests),"direct_ms":round(d/1e6,6),
            "ordered_ms":round(f/1e6,6),"direct_over_ordered":round(d/f,3)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bits",type=int,nargs="+",help="register widths, default 64 and 256")
    ap.add_argument("--rounds",type=int,default=3,help="timed repetitions per workload")
    ap.add_argument("--quick",action="store_true",help="shorter workloads, default width 64")
    ap.add_argument("--python-only",action="store_true",help="skip the optional native build")
    ap.add_argument("--json",action="store_true",help="print machine-readable results")
    args = ap.parse_args()
    widths = args.bits or ([64] if args.quick else [64,256])
    if min(widths)<1 or args.rounds<1 or (max(widths)>4096 and not args.python_only):
        ap.error("Use positive rounds and bit widths, up to 4096 bits for native")
    reports = [benchmark(bits,args.rounds,args.quick,args.python_only) for bits in widths]
    if args.json:
        print(json.dumps(reports,indent=2))
        return
    for q in reports:
        print(f'{q["bits"]}-bit registers, {q["count_bits"]}-bit counts, '
              f'median of {q["rounds"]} runs in ms')
        print('backend      setup      plan    compose      apply      batch     binary   prepared')
        for name,x in q["engines"].items():
            print(f'{name:8s} {x["setup_ms"]:9.3f} {x["plan_ms"]:9.3f} '+
                  " ".join(f"{v:10.4f}" for v in x["median_ms"].values()))
        if "python_over_native" in q:
            print("Python / native               "+" ".join(
                f"{ratio:9.2f}x" for ratio in q["python_over_native"].values()))
        r = q["rotation"]
        print(f'Affine rotation    {r["points"]:,} points    {r["direct_ms"]:.4f} ms direct    '
              f'{r["ordered_ms"]:.4f} ms ordered    {r["direct_over_ordered"]:.2f}x')
        print(f'Checked outputs    SHA-256 {q["checksum_sha256"]}')


if __name__=="__main__":
    main()
