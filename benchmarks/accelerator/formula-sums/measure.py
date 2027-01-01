"""Compare full first-call reading with the original syntax-tree reader."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from common import with_fallback
from screen import inputs, same, screen, load, NAMES, read

LABELS = ("Original",*NAMES)
BLOCKS = 7


def plan(turn, names):
    rng = Random(773509)
    jobs = []
    for group,key,j,source,params in inputs():
        want = read(source,params)
        stamp = json.dumps([source,params,want],separators=(",",":"),sort_keys=True)
        meta = [group,key,j,want[0],sha256(stamp.encode("ascii")).hexdigest()]
        order = []
        for _ in range(BLOCKS):
            block = list(range(len(names)))
            rng.shuffle(block)
            order.extend(block)
        jobs.append((meta,source,params,want,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    yield from jobs if turn==1 else jobs[::-1]


def record(turn,dest):
    # Some intentionally malformed test strings warn before syntax checking.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",SyntaxWarning)
        totals,errors,hits = screen()
    names = [k for k in LABELS if k not in errors]
    readers = [read]+[with_fallback(load("readers",k)["read"],read) for k in names[1:]]
    print("Screened",totals,"excluded",errors,"hits",hits,flush=True)
    with dest.open("x",encoding="ascii") as f:
        print(json.dumps([turn,platform.python_version(),totals,errors,hits,names]),file=f)
        for meta,source,params,want,order in plan(turn,names):
            times = []
            for i in order:
                fn = readers[i]
                values = params.copy()
                start = perf_counter_ns()
                got = fn(source,values)
                elapsed = perf_counter_ns()-start
                assert same(got,want) and values==params,(names[i],meta)
                times.append(elapsed)
            print(json.dumps([meta,times],separators=(",",":")),file=f,flush=True)
    print("Verified all timed reads in pass",turn)


def replay(turn):
    records = (HERE/"measurements"/f"read-{turn}.jsonl").read_bytes().splitlines()
    t,version,totals,errors,hits,names = json.loads(records[0])
    assert t==turn and names==[k for k in LABELS if k not in errors]
    assert sorted(hits)==sorted(names[1:]) and all(0<=v<=144 for v in hits.values())
    assert len(hits)+len(errors)==24 and sum(totals.values())==3742
    rows = {}
    calls = 0
    for record,(expected,_,_,_,order) in zip(records[1:],plan(turn,names),strict=True):
        meta,times = json.loads(record)
        assert meta==expected and len(times)==len(order)
        assert all(type(x) is int and x>0 for x in times)
        rows[tuple(meta[:4])] = {k:median(x for i,x in zip(order,times) if i==j)
                                for j,k in enumerate(names)}
        calls += len(times)
    assert len(rows)==144 and calls==144*len(names)*BLOCKS
    return version,totals,errors,hits,rows,calls


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--turn",type=int,choices=(1,2),required=True)
    ap.add_argument("--dest",type=Path,required=True)
    args = ap.parse_args()
    record(args.turn,args.dest)
