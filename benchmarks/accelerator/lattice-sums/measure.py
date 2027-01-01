"""Time one complete paired-floor calculation on a valid input."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import (FAMILIES, NAMES, load, validate, behavior, screen, periodic, geometry, cubic, FOURTH,
                   reference_fourth)

SIZES = 8, 200000, 10**15
SEEDS = 725321, 2831879
BLOCKS = 7
LABELS = ("Original", *NAMES, "specialist", "loop")


def problems():
    for family, seed in zip(FAMILIES,SEEDS):
        for i,key in enumerate(NAMES):
            app = load(family,key)
            for n in SIZES:
                job = app["generate"](seed+i,n)
                assert type(job) is tuple and job[0] == n and job == app["generate"](seed+i,n)
                validate(*job)
                period, hits, changes = behavior(job)
                if n >= 1000:
                    assert 20 <= hits <= 980 and changes >= 10
                if family == "transfer":
                    _,(a,_,d),_,(p,_,r),_,_ = job
                    assert period > 10**6 and a*r != p*d
                want = geometry(*job,cubic,reference_fourth)
                if period <= 1024:
                    assert want == periodic(*job)
                if n == 8:
                    assert want == app["direct"](*job)
                stamp = sha256(json.dumps(job,separators=(",",":")).encode("ascii")).hexdigest()
                yield [family,key,n,period,hits,changes,stamp,str(want)], job, want


def plan(turn, names):
    rng = Random(739457)
    tasks = []
    for meta, job, want in problems():
        count = len(names) - int(job[0] == SIZES[-1])
        order = []
        for _ in range(BLOCKS):
            block = list(range(count))
            rng.shuffle(block)
            order.extend(block)
        tasks.append((meta,job,want,order if turn == 1 else order[::-1]))
    rng.shuffle(tasks)
    yield from tasks if turn == 1 else tasks[::-1]


def record(turn,dest):
    counts, failures = screen()
    print("Checked",counts,failures,flush=True)
    names = [k for k in LABELS if k not in failures]
    solvers = [geometry, *[load("solvers",key)["solve"] for key in names[1:-2]]]
    others = {(group,key):(load(folder,key)["solve"],load(group,key)["direct"])
              for group,folder in zip(FAMILIES,("specialists","experts")) for key in NAMES}
    with dest.open("x",encoding="ascii") as f:
        print(json.dumps([turn,platform.python_version(),counts,failures,names]),file=f)
        for meta, job, want, order in plan(turn,names):
            functions = [*solvers,*others[tuple(meta[:2])]]
            shared = (*job,cubic,FOURTH)
            special = (*job,cubic) if meta[0] == "applications" else shared
            args = [shared]*len(solvers)+[special,job]
            times = []
            for i in order:
                fn,data = functions[i],args[i]
                start = perf_counter_ns()
                result = fn(*data)
                took = perf_counter_ns()-start
                assert type(result) is int and result == want,(meta,names[i],result)
                times.append(took)
            print(json.dumps([meta,times],separators=(",",":")),file=f,flush=True)
    print("Verified entire comparison",turn)


def replay(turn):
    rows = (HERE/"measurements"/f"application-{turn}.jsonl").read_bytes().splitlines()
    t,version,counts,failures,names = json.loads(rows[0])
    assert t == turn and names == [key for key in LABELS if key not in failures]
    assert sum(counts.values()) == 5052
    answers = {}
    calls = 0
    for line,(expected,_,_,order) in zip(rows[1:],plan(turn,names),strict=True):
        meta, times = json.loads(line)
        assert meta == expected and len(times) == len(order)
        assert all(type(v) is int and v > 0 for v in times)
        calls += len(times)
        answers[tuple(meta[:3])] = {names[i]:median(x for j,x in zip(order,times) if j==i)
                                  for i in range(max(order)+1)}
    assert len(answers) == 144
    return version, counts, failures, names, calls, answers


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--turn",type=int,required=True,choices=(1,2))
    ap.add_argument("--dest",type=Path,required=True)
    opts = ap.parse_args()
    record(opts.turn,opts.dest)
