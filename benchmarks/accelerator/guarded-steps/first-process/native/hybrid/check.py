"""Differential tests for the Python binding, interpreter, proof and compiler."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from stepfast import StepFast

LO, HI = -(1 << 63), (1 << 63)-1
UNIT = "def initial(seed):\n    return seed,\ndef step(x):\n    "
MOVE = """def initial(seed):
    return seed, 0, 0, 0
def step(j, v, x, s):
    return j, v + j, x + v, s + x
"""
MIXED = """def initial(seed):
    return 0, seed
def step(n, x):
    if n < 5000:
        x += 1
    else:
        x = (x * 48271) % 2147483647
    return n + 1, x
"""
RING = """def initial(seed):
    return 1, 2, seed
def step(a, b, c):
    return b, c, a
"""
LIMIT = """def initial(seed):
    return seed, 1
def step(x, n):
    if x >= 5000 and n > 0:
        n = 0
        x = 9223372036854775807
    x += 1
    return x, n
"""


def rejects(kind, function, *args):
    try:
        function(*args)
    except kind:
        return
    raise AssertionError((kind,args))


def check(engine):
    for n in (0,1,4,5,6,7,48,49,256,1000,100_003,1_000_000):
        result = engine.report(MOVE,1,n)
        assert result["state"]==(1,n,n*(n-1)//2,n*(n-1)*(n-2)//6)
        if n>256:
            assert result["polynomial"]>=n-8
        ring = engine.report(RING,-13,n)
        values = (1,2,-13)*2
        assert ring["state"]==values[n%3:n%3+3]
        if n>256:
            assert ring["cycle"]>=n-12
    for start in (-7,0,127,88323):
        x = start
        for n in range(50001):
            if n in {0,8,87,4999,5000,5001,5018,10000,50000}:
                r = engine.report(MIXED,start,n)
                assert r["state"]==(n,x)
                if n==50000:
                    assert r["native"]>0 and r["polynomial"]>0
            x = x+1 if n<5000 else x*48271%2147483647
    assert engine.run(LIMIT,0,5000)==(5000,1)
    rejects(ValueError,engine.run,LIMIT,0,5001)
    rejects(ValueError,engine.run,MOVE,1,100000000)
    rejects(ValueError,engine.run,UNIT+"return x + 1,",HI-100,101)
    assert engine.run(UNIT+"return x + 1,",HI-100,100)==(HI,)
    assert engine.run(UNIT+"return -9223372036854775808 % -1,",LO,10_000)==(0,)
    rejects(ValueError,engine.run,UNIT+"return -9223372036854775808 // -1,",LO,10_000)
    rejects(ValueError,engine.run,UNIT+"return -x,",LO,1)
    rejects(ValueError,engine.run,UNIT+"return x * x,",HI,1)
    for v in (LO-1, HI+1):
        rejects(ValueError,engine.run,MOVE,v,0)
    for v in (True,False,None,2.0):
        rejects(TypeError,engine.run,MOVE,v,0)
        rejects(TypeError,engine.run,MOVE,1,v)
    for v in (-1,100000001):
        rejects(ValueError,engine.run,MOVE,0,v)
    for bad in ("", "x"*131073, MOVE+"\0", MOVE+"é", b"\xff",
                UNIT+"return y,", UNIT+"if x:\n        y = 1\n    return y,",
                UNIT+"return x,\n    return 2,", UNIT+"return (-9223372036854775809),"):
        rejects(ValueError,engine.run,bad,0,8)
    # Independent per-call storage, including calls which build their own code.
    def worker(k):
        value = engine.run(MIXED.encode(),k,8000)
        x = k+5000
        for _ in range(3000):
            x = x*48271%2147483647
        return value==(8000,x)
    with ThreadPoolExecutor(4) as pool:
        assert all(pool.map(worker,range(64)))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("library",type=Path,nargs="?")
    options = ap.parse_args()
    check(StepFast(options.library))
    print("Checked direct execution, jumps, resumed native work, 64 concurrent calls and error paths.")
