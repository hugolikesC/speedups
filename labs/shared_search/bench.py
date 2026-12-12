#!/usr/bin/env python3
"""Time whole queries against ordinary, fixed-direction and independent controls."""
import argparse
from functools import partial
from itertools import accumulate
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

from covered import LOG, ORDER, CATALOG, Plan, contains, has_inversion, direct_inversion, intersects


class Fixed:
    """Ordinary one-ended blocked loop using the same width sequence."""
    def __init__(self,plan,backward):
        self.first = plan.first
        self.limit = plan.limit
        self.backward = backward

    def __call__(self,n,left,right=None):
        if right is None:
            right = left
        lo,hi,width = 0,n,self.first
        grow = False
        while lo<hi:
            if self.backward:
                start = max(lo,hi-width)
                if right(start,hi):
                    return True
                hi = start
            else:
                end = min(hi,lo+width)
                if left(lo,end):
                    return True
                lo = end
            if grow and width<self.limit:
                width = min(self.limit,width*2)
            grow = not grow
        return False


class Independent:
    """Alternate separate searches until either can answer the whole query."""
    def __init__(self,plan):
        self.first = plan.first
        self.limit = plan.limit

    def __call__(self,n,left,right=None):
        if right is None:
            right = left
        lo,hi,width = 0,n,self.first
        grow = False
        while lo<n:
            end = min(n,lo+width)
            if left(lo,end):
                return True
            if end==n:
                return False
            lo = end
            start = max(0,hi-width)
            if right(start,hi):
                return True
            hi = start
            if grow and width < self.limit:
                width = min(self.limit,width*2)
            grow = not grow
        return False


class Trace:
    """Record offered candidate intervals on a separate untimed pass."""
    def __init__(self,policy):
        self.first = policy.first
        self.policy = policy
        self.ranges = []

    def __call__(self,n,left,right=None):
        def counted(fn):
            def wrapper(lo,hi):
                if not 0 <= lo < hi <= n:
                    raise AssertionError("bad candidate block")
                self.ranges.append((lo,hi))
                return fn(lo,hi)
            return wrapper
        return self.policy(n,counted(left),counted(right or left))

    def stats(self):
        offered = unique = frontier = 0
        for a,b in sorted(self.ranges):
            offered += b-a
            unique += max(0,b-max(frontier,a))
            frontier = max(frontier,b)
        return {"calls":len(self.ranges),"offered":offered,"repeated":offered-unique}


def request_log(n):
    data = bytearray()
    for i in range(n):
        line = f"seq={i:08d} shard={i%23:02d} status=200 bytes={i*7919%1000000:06d}"
        data.extend(line.encode("ascii").ljust(63)+b"\n")
    return bytes(data)


def locations(n):
    return (("tiny",None),("early",n//32),("late",n-1-n//32),("none",None))


def direct_contains(data, token):
    return token in data


def native_backward(data, token):
    return data.rfind(token)>=0


def direct_overlap(items, selected):
    return not selected.isdisjoint(items)


def fixtures():
    n = 32768
    data = request_log(n)
    token = b"status=503"
    for kind,pos in (*locations(n),("first",0),("last",n-1)):
        blob = data[:128] if kind=="tiny" else data
        if pos is not None:
            at = data.index(b"status=200",64*pos,64*(pos+1))
            blob = data[:at]+token+data[at+len(token):]
        yield ("log-"+kind,len(blob)-len(token)+1,LOG,
               {"direct":partial(direct_contains,blob,token),
                "native-back":partial(native_backward,blob,token)},
               partial(contains,blob,token))

    n = 65536
    times = tuple(accumulate(10+(i*7919%199) for i in range(n+1)))
    for kind,pos in locations(n):
        vals = times[:9] if kind=="tiny" else times
        if pos is not None:
            vals = times[:pos]+(times[pos+1],times[pos])+times[pos+2:]
        yield ("order-"+kind,len(vals)-1,ORDER,
               {"direct":partial(direct_inversion,vals)},partial(has_inversion,vals))

    items = tuple(70000+3*i for i in range(n))
    base = frozenset(70001+3*i for i in range(192))
    for kind,pos in locations(n):
        batch = items[:8] if kind=="tiny" else items
        wanted = base if pos is None else base|{items[pos]}
        yield ("set-"+kind,len(batch),CATALOG,
               {"direct":partial(direct_overlap,batch,wanted)},partial(intersects,batch,wanted))


def time_call(fn,expected,loops):
    start = perf_counter_ns()
    for _ in range(loops):
        if fn() is not expected:
            raise AssertionError("incorrect search")
    return (perf_counter_ns()-start)/loops


def measure(case,rng,repeats):
    name,n,default,ordinary,query = case
    expected = ordinary["direct"]()
    policies = {
        "front": Fixed(default,False),
        "back": Fixed(default,True),
        "independent": Independent(default),
        "flat": Plan(default.first,default.first),
        "shared": default,
        "weighted": Plan(default.first,default.limit,(1,3)),
    }
    calls = dict(ordinary)
    counts = {}
    for label,policy in policies.items():
        obs = Trace(policy)
        if query(obs) is not expected:
            raise AssertionError("instrumented result mismatch")
        counts[label] = obs.stats()
        if label!="independent" and counts[label]["repeated"]:
            raise AssertionError("overlapping candidate assignment")
        if not expected and n>default.first and label!="independent" and counts[label]["offered"]!=n:
            raise AssertionError("incomplete miss")
        calls[label] = partial(query,policy)
    loops = 512 if n<=default.first else 1
    rounds = []
    for j in range(repeats+2):
        order = list(calls)
        rng.shuffle(order)
        ns = {label:time_call(calls[label],expected,loops) for label in order}
        if j>=2:
            rounds.append(dict(order=order,ns=ns))
    med = {label:median(r["ns"][label] for r in rounds) for label in calls}
    return dict(name=name,size=n,answer=expected,first=default.first,limit=default.limit,
                loops=loops,counts=counts,median_ns=med,rounds=rounds)


def table(results):
    fields = ("direct","native-back","front","back","independent","flat","shared","weighted")
    print("Case | Direct | Native back | Front | Back | Independent | Flat | Shared | Weighted | Direct / shared")
    print("---|---:|---:|---:|---:|---:|---:|---:|---:|---:")
    for case in results["cases"]:
        m = case["median_ns"]
        times = [f"{m[k]/1000:.3f}" if k in m else "—" for k in fields]
        print(" | ".join([case["name"]]+times+[f"{m['direct']/m['shared']:.2f}×"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repeat",type=int,default=21)
    p.add_argument("--json",action="store_true")
    p.add_argument("--report",type=Path)
    args = p.parse_args()
    if args.report:
        table(json.loads(args.report.read_bytes()))
        return
    if args.repeat<1:
        p.error("repeat must be positive")
    seed = 83997
    rng = Random(seed)
    results = dict(seed=seed,repeat=args.repeat,os=platform.system(),
                   machine=platform.machine(),python=platform.python_version(),
                   cases=[measure(case,rng,args.repeat) for case in fixtures()])
    if args.json:
        print(json.dumps(results,sort_keys=True,allow_nan=False))
    else:
        table(results)


if __name__=="__main__":
    main()
