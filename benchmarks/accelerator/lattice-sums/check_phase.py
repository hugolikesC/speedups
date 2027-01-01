"""Exercise exact equality, adjacent phases and whole-unit offsets of a selected method."""
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import load, LIMIT, RELATIONS, periodic, cubic, direct, FOURTH, validate


def more():
    rng = Random(312713)
    for i in range(9000):
        a = rng.choice((-9,-5,-2,-1,0,1,2,3,7,rng.randint(-60,60)))
        d = rng.randrange(1,29)
        q = rng.randint(-100,100)
        b = rng.choice((0,1,-1, q, q+a, q-a, q+d+1, q+d-1, q-d, q+d+a, q+d-a, q+1))
        scale = rng.randrange(1,10)
        p = a*scale
        if i%3 == 0:
            p += rng.choice((-1,1))
        r = d*scale
        rel = rng.choice(tuple(RELATIONS))
        left = a,b,d
        right = p,q*scale+rng.randrange(scale),r
        yes,no = (tuple(rng.randint(-10**6,10**6) for _ in range(10)) for _ in range(2))
        n = rng.choice((0,1,2,3,4,5,7,8,27,99,301,LIMIT,LIMIT-1)) if i%3 else rng.randrange(81)
        job = n,left,rel,right,yes,no
        validate(*job)
        yield job, periodic(*job) if n > 500 else direct(*job)


def check(fn):
    if not __debug__:
        raise RuntimeError("enable assertions")
    count = 0
    for job,want in more():
        got = fn(*job,cubic,FOURTH)
        assert type(got) is int and got == want,(job,want,got)
        count += 1
    return count


if __name__ == "__main__":
    print("Verified", check(load("solvers","R")["solve"]), "phase comparisons")
