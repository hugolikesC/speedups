"""Check degree-four sums on entire signed schedules and measure one call."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import runpy
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from oracle import oracle, progression, value
from control import inputs, cubic, solve as compare_lines, reference_fourth
from geometry import primitive

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SHAPES = ("small divisors", "dense", "one term", "long chain", "flat", "primitive")
SIZES = (8, 200000, 10**9, 10**15)
GROUPS = ("initial", "transfer")
BLOCKS = 7
EDGE = 10**30


def solvers():
    funcs = {"Reference": reference_fourth}
    for name in NAMES:
        funcs[name] = runpy.run_path(str(HERE/"solvers"/name/"solver.py"))["solve"]
    return funcs


def direct(n, a, b, d, c):
    assert n <= 1024
    return sum(value(x,(a*x+b)//d,c) for x in range(n))


def weights(rng, bound=10**6):
    return tuple(rng.randint(-bound,bound) for _ in range(15))


def cases():
    rng = Random(810033)
    for k in range(15):
        c = tuple(int(j == k) for j in range(15))
        for n, a, b, d in ((0, 0, 0, 1), (1, 1, -1, 2), (13, -3, -10, 7),
                            (61, EDGE, 4*EDGE, EDGE-1), (129, -4*EDGE, -4*EDGE, 1)):
            job = n,a,b,d,c
            yield "basis", job, direct(*job)
    for i in range(540):
        n = rng.randrange(140)
        d = rng.choice((1, 7, 31, EDGE, rng.randrange(1,EDGE)))
        a = rng.choice((0, 1, -1, d, -d, 1-d, d-1, rng.randint(-4*EDGE,4*EDGE)))
        b = rng.choice((0, 1, -1, d, d-1, rng.randint(-4*EDGE,4*EDGE)))
        c = weights(rng, 10**160 if i%11 == 0 else 10**6)
        if i%6 == 0:
            c = (*c[:10], 0,0,0,0,0)
        job = n,a,b,d,c
        want = direct(*job)
        if i%10 == 0:
            assert want == oracle(*job)
        yield "small", job, want
    for i in range(96):
        n = rng.choice((10**15, 10**15-1, 10**10+7))
        a = rng.randint(-4*EDGE,4*EDGE)
        b = rng.randint(-4*EDGE,4*EDGE)
        d = rng.randint(1, 137)
        c = weights(rng)
        job = n,a,b,d,c
        want = progression(*job)
        assert oracle(*job) == want
        yield "period", job, want
    for i in range(36):
        n = 10**15-i
        a,b,d = rng.randint(-EDGE,EDGE), rng.randint(-EDGE,EDGE), rng.randrange(1,EDGE)
        c = weights(rng, 10**160 if i%4 == 0 else 10**6)
        y = (a*(n-1)+b)//d
        full = oracle(n,a,b,d,c)
        prev = oracle(n-1,a,b,d,c)
        assert full-prev == value(n-1,y,c)
        yield "difference", (n,a,b,d,c), full
        yield "difference", (n-1,a,b,d,c), prev


def screen():
    operations = solvers()
    failures = {}
    counts = {}
    for label, args, want in cases():
        counts[label] = counts.get(label,0)+1
        for key, fn in operations.items():
            if key in failures:
                continue
            try:
                got = fn(*args, cubic)
                if type(got) is int and got == want:
                    continue
                cause = "mismatch"
            except Exception as exc:
                cause = type(exc).__name__
            failures[key] = [label, counts[label], cause]
    # Keep all large and alternating controls, plus every fifteenth short one.
    for i,(group, args, want) in enumerate(inputs()):
        if group == "small" and i%15:
            continue
        counts["paired"] = counts.get("paired",0)+1
        for key, fn in operations.items():
            if key in failures:
                continue
            try:
                got = compare_lines(*args,cubic,fn)
                if type(got) is int and got == want:
                    continue
                cause = "mismatch"
            except Exception as exc:
                cause = type(exc).__name__
            failures[key] = ["paired",counts["paired"],cause]
    assert "Reference" not in failures
    return counts, failures


def jobs():
    pair = [1,1]
    while sum(pair[-2:]) <= EDGE:
        pair.append(sum(pair[-2:]))
    for group, seed in zip(GROUPS,(764107,3075409)):
        rng = Random(seed)
        for shape in SHAPES:
            for j in range(16):
                n = SIZES[j%4]
                a,b,d = rng.randint(-10**15,10**15), rng.randint(-10**15,10**15), rng.randrange(1,10**15)
                c = weights(rng)
                if shape == "small divisors":
                    d = rng.randrange(1,129)
                    a,b = rng.randint(-100,100), rng.randint(-150,150)
                if shape == "one term":
                    index = 10+rng.randrange(5)
                    c = tuple(z if i == index else 0 for i,z in enumerate(c))
                if shape == "long chain":
                    k = rng.randint(54,len(pair)-1)
                    a, d = pair[k-1]*rng.choice((-1,1)), pair[k]
                    b = rng.randint(-d,d)
                if shape == "flat":
                    a = rng.choice((-2,-1,0,1,2))
                    d = rng.choice((10**15, EDGE, 10**12))
                    b = rng.choice((-d-1,-1,0,1,d-1))
                if shape == "primitive":
                    c = primitive(c[:10])
                    d = rng.choice((17,491,10007,rng.randrange(2,10**10)))
                    a = rng.randint(-d,d)
                    b = rng.randint(-3*d,3*d)
                args = (n,a,b,d,c)
                want = oracle(*args)
                if n == 8:
                    assert want == direct(*args)
                elif d <= 256:
                    assert want == progression(*args)
                ident = sha256(json.dumps(args,separators=(",",":")).encode("ascii")).hexdigest()
                yield [group,shape,j,n,ident,str(want)],args,want


def plan(turn, methods):
    rng = Random(9744191)
    items = list(jobs())
    rng.shuffle(items)
    planned = []
    for record, args, want in items:
        order = []
        for _ in range(BLOCKS):
            block = list(range(len(methods)))
            rng.shuffle(block)
            order.extend(block)
        planned.append((record,args,want,order if turn == 1 else order[::-1]))
    yield from planned if turn == 1 else planned[::-1]


def record(turn, dest):
    counts, failures = screen()
    print(counts, failures, flush=True)
    all_methods = solvers()
    names = [k for k in all_methods if k not in failures]
    methods = [all_methods[k] for k in names]
    with dest.open("x",encoding="ascii") as f:
        print(json.dumps([turn,platform.python_version(),counts,failures,names]),file=f)
        for meta, args, want, order in plan(turn,names):
            ts = []
            data = (*args,cubic)
            for i in order:
                fn = methods[i]
                start = perf_counter_ns()
                result = fn(*data)
                elapsed = perf_counter_ns()-start
                assert type(result) is int and result == want,(names[i],meta)
                ts.append(elapsed)
            print(json.dumps([meta,ts],separators=(",",":")),file=f,flush=True)
    print("Verified quartic timing pass",turn)


def replay(turn):
    raw = (HERE/"measurements"/f"quartic-{turn}.jsonl").read_bytes().splitlines()
    t, version, counts, failures, names = json.loads(raw[0])
    assert t == turn and names == [k for k in ("Reference",*NAMES) if k not in failures]
    result = {}
    for line,(record,_,_,order) in zip(raw[1:],plan(turn,names),strict=True):
        meta,ts = json.loads(line)
        assert meta == record and len(ts) == len(order) and all(type(x) is int and x > 0 for x in ts)
        result[tuple(meta[:3])] = {k:median(x for i,x in zip(order,ts) if i == j)
                                  for j,k in enumerate(names)}
    assert len(result) == 192
    return version,counts,failures,names,result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("screen","record"))
    ap.add_argument("--turn",type=int,choices=(1,2))
    ap.add_argument("--dest",type=Path)
    args = ap.parse_args()
    if args.action == "screen":
        print(screen())
    else:
        record(args.turn,args.dest)
