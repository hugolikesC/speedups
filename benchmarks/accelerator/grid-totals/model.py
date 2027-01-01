"""Application checks and independent examples for totals on a clipped integer grid."""
from collections import Counter
from math import gcd
from pathlib import Path
from random import Random
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from control import original, oracle, direct, columns, transpose, fourth, cubic

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
FAMILIES = ("applications", "transfer")
LIMIT = 10**15
SIZES = ((3,4),(640,480),(LIMIT,LIMIT-37))
SEEDS = (1247501,6454001)


def load(folder, key):
    name = {"applications":"workload", "transfer":"workload", "specialists":"specialist",
            "experts":"specialist", "solvers":"solver", "cases":"cases"}[folder]
    assert key in NAMES
    return runpy.run_path(str(HERE/folder/key/(name+".py")))


def validate(width,height,rules,c):
    assert all(type(n) is int and 0 <= n <= LIMIT for n in (width,height))
    assert type(rules) is tuple and 0 <= len(rules) <= 48
    for line in rules:
        assert type(line) is tuple and len(line) == 3
        u,v,w = line
        assert all(type(x) is int for x in line)
        assert abs(u) <= LIMIT and abs(v) <= LIMIT and abs(w) <= LIMIT**2
    assert type(c) is tuple and len(c) == 10
    assert all(type(x) is int and abs(x) <= 10**6 for x in c)


def application(group,k,seed,width,height):
    f = load(group,k)
    job = f["generate"](seed,width,height)
    assert type(job) is tuple and job[:2] == (width,height), (group,k,job)
    validate(*job)
    mixed = [(u,v) for u,v,w in job[2] if u and v]
    assert mixed
    if group == "transfer":
        assert max(abs(v)//gcd(u,v) for u,v in mixed) > 10**6, (k,seed,mixed)
    return job,f["direct"]


def applications(group, keys=NAMES, check_specialist=True):
    folder = "specialists" if group == "applications" else "experts"
    for k in keys:
        expert = load(folder,k)["solve"] if check_specialist else None
        for i,(w,h) in enumerate(((0,0),(0,49),(50,0),(1,1),(3,4),(9,1),(1,21),
                                  (7,28),(23,15),(31,83),(68,67),(123,91))):
            seed = 0 if i == 0 else 13333*i+NAMES.index(k)
            job,loop = application(group,k,seed,w,h)
            want = direct(*job)
            assert loop(*job) == want, ("loop",group,k,job,want,loop(*job))
            assert original(*job) == columns(*job) == columns(*transpose(*job)) == want, (group,k,job,want)
            if expert:
                got = expert(*job,cubic,fourth)
                assert type(got) is int and got == want, ("expert",group,k,job,want,got)
            yield group,(k,i),job,want


def known(keys=NAMES):
    for k in keys:
        rows = load("cases",k)["cases"]()
        assert type(rows) is tuple and len(rows) == 4
        for j,(label,*args,want) in enumerate(rows):
            assert type(label) is str and type(want) is int, (k,label)
            job = tuple(args)
            validate(*job)
            got = original(*job)
            assert got == want, (k,label,job,want,got)
            assert original(*transpose(*job)) == want, (k,label)
            if max(job[:2]) < 400:
                assert direct(*job) == want
            yield "closed",(k,j),job,want


def generated():
    rand = Random(628351)
    def weights():
        return tuple(rand.randint(-10**6,10**6) for _ in range(10))
    for i in range(1600):
        w = rand.randint(1,31) if i%11 else rand.randrange(4)
        h = rand.randint(1,32) if i%19 else rand.randrange(4)
        x,y = rand.randrange(w or 1),rand.randrange(h or 1)
        rules = []
        count = 48 if i%32 == 0 else rand.randrange(15)
        for j in range(count):
            r = rand.choice((0,1,3,7,31,LIMIT))
            u,v = rand.randint(-r,r),rand.randint(-r,r)
            diff = rand.choice((0,0,1,-1,rand.randint(0,7*r)))
            if not u and not v and i%5:
                diff = abs(diff)
            rules.append((u,v,u*x+v*y+diff))
        if i%7 == 0 and count:
            rules[-1] = tuple(-t for t in rules[0])
        if i%23 == 0 and count>2:
            rules[-2] = rules[1]
        job = (w,h,tuple(rules),weights())
        validate(*job)
        want = direct(*job)
        assert columns(*job) == original(*job) == want, job
        yield "small",i,job,want

    for i in range(180):
        length = rand.randint(1,LIMIT)
        height = rand.choice((LIMIT,rand.randint(1,LIMIT),length,1))
        x,y = rand.randrange(length),rand.randrange(height)
        rules = []
        for j in range(rand.randrange(1,9)):
            a = rand.randint(-10**7,10**7)
            b = rand.choice((-1,0,1,rand.randint(-10**7,10**7)))
            rules.append((a,b,a*x+b*y+rand.choice((0,1,rand.randrange(length)))))
        job = length,height,tuple(rules),weights()
        validate(*job)
        want = original(*job,oracle)
        assert original(*job) == original(*transpose(*job)) == want, job
        yield "large",i,job,want


def all_cases():
    yield from generated()
    yield from known()
    for group in FAMILIES:
        yield from applications(group)


def screen():
    if not __debug__:
        raise RuntimeError("enable assertions")
    methods = {k:load("solvers",k)["solve"] for k in NAMES}
    failed = {}
    counts = Counter()
    for group,label,job,want in all_cases():
        counts[group] += 1
        for k,fn in methods.items():
            if k in failed:
                continue
            try:
                value = fn(*job,fourth)
                if type(value) is not int or value != want:
                    failed[k] = (group,label,"wrong answer")
            except Exception as exc:
                failed[k] = (group,label,type(exc).__name__)
    return dict(counts),failed


if __name__ == "__main__":
    print(screen())
