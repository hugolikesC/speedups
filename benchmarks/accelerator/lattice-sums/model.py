"""Generate and check complete applications that compare two floor schedules."""
from math import gcd, lcm
from pathlib import Path
from random import Random
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from control import RELATIONS, LIMIT, cubic, direct, periodic, reference_fourth, inputs, solve as geometry

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
FAMILIES = ("applications", "transfer")
FOURTH = runpy.run_path(str(HERE/"quartic/solvers/BW/solver.py"))["solve"]


def load(folder, key):
    name = {"applications":"workload", "transfer":"workload", "specialists":"specialist",
            "experts":"specialist", "solvers":"solver", "cases":"cases"}[folder]
    assert key in NAMES
    return runpy.run_path(str(HERE/folder/key/(name+".py")))


def validate(n, left, rel, right, yes, no):
    assert type(n) is int and 0 <= n <= LIMIT
    assert type(rel) is str and rel in RELATIONS
    for line in (left,right):
        assert type(line) is tuple and len(line) == 3 and all(type(x) is int for x in line)
        a,b,d = line
        assert abs(a) <= LIMIT and abs(b) <= LIMIT and 1 <= d <= LIMIT
    for c in (yes,no):
        assert type(c) is tuple and len(c) == 10
        assert all(type(x) is int and abs(x) <= 10**6 for x in c)


def behavior(job):
    n,(a,b,d),rel,(p,q,r),yes,no = job
    length = min(1000,n)
    test = RELATIONS[rel]
    bits = [test((a*x+b)//d,(p*x+q)//r) for x in range(length)]
    period = lcm(d//gcd(a,d), r//gcd(p,r))
    return period, sum(bits), sum(u != v for u,v in zip(bits,bits[1:]))


def application_cases(complete=True):
    for group, folder in zip(FAMILIES, ("specialists","experts")):
        for k,key in enumerate(NAMES):
            app = load(group,key)
            check = load(folder,key)["solve"] if group == "applications" or complete else None
            for i,n in enumerate((0, 1, 2, 31, 211, 1000, 200000, 10**12+19, 10**15)):
                seed = 1453031+5*k+i
                job = app["generate"](seed,n)
                assert type(job) is tuple and job == app["generate"](seed,n) and job[0] == n
                validate(*job)
                period,active,flips = behavior(job)
                if n >= 1000:
                    assert 20 <= active <= 980 and flips >= 10, (group,key,i,active,flips)
                if group == "transfer":
                    a,_,d = job[1]
                    p,_,r = job[3]
                    assert period > 10**6 and a*r != d*p, (key,i,period)
                if n <= 1000:
                    want = direct(*job)
                    assert app["direct"](*job) == want
                else:
                    want = geometry(*job,cubic,reference_fourth)
                    if period <= 1024:
                        assert periodic(*job) == want
                if check:
                    fn_args = (cubic,) if group == "applications" else (cubic,FOURTH)
                    result = check(*job,*fn_args)
                    assert type(result) is int and result == want, (group,key,i,result,want)
                assert geometry(*job,cubic,FOURTH) == want, (group,key,i)
                yield group, (key,i), job, want


def generated():
    rng = Random(931344)
    for j in range(600):
        n = rng.choice((0, 1, 2, 3, 5, 8, 41, 129, 700)) if j%9 else 10**15-j
        d = rng.choice((2, 19, 223, LIMIT, rng.randint(2,LIMIT)))
        a = rng.randint(1-LIMIT, LIMIT-1)
        b = rng.choice((0, -d, d-1, -1, 1, rng.randint(-LIMIT,LIMIT)))
        dx = rng.choice((-1,0,1))
        step = rng.choice((-d,-d+1,-1,0,1,d-1,d))
        right = (a+dx, min(LIMIT,max(-LIMIT,b+step)), d)
        if j%5 == 0:
            right = (-a,-b,rng.randint(1,LIMIT))
        if j%7 == 0:
            a = 0
        if j%11 == 0:
            d = 1
        rel = rng.choice(tuple(RELATIONS))
        yes,no = (tuple(rng.randint(-10**6,10**6) for _ in range(10)) for _ in range(2))
        if j%13 == 0:
            no = yes
        job = n, (a,b,d), rel, right, yes, no
        validate(*job)
        want = direct(*job) if n <= 1000 else geometry(*job,cubic,reference_fourth)
        yield "signed", j, job, want


def all_cases():
    yield from application_cases()
    yield from generated()
    for j,(group,job,want) in enumerate(inputs()):
        yield group,j,job,want


def screen():
    fns = {"Original":geometry, **{k:load("solvers",k)["solve"] for k in NAMES}}
    failed, counts = {}, {}
    for group,index,job,want in all_cases():
        counts[group] = counts.get(group,0)+1
        for key,fn in fns.items():
            if key in failed:
                continue
            try:
                got = fn(*job,cubic,FOURTH)
                if type(got) is int and got == want:
                    continue
                reason = "mismatch"
            except Exception as error:
                reason = type(error).__name__
            failed[key] = [group,index,reason]
    assert "Original" not in failed, failed
    return counts,failed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    print(screen())
