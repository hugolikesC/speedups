#!/usr/bin/env python3
"""Run independent task checks and time ordinary calls and complete generators in isolation."""
import argparse
from functools import partial
import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns
from types import GeneratorType

from fixtures import STARTS, adjacency, bfs, bidirectional, cases, hash_count, marker, merge_count, probe_count


def drain(factory):
    stream = factory()
    if not isinstance(stream,GeneratorType):
        raise TypeError("factory did not create a generator")
    steps = 0
    while True:
        steps += 1
        try:
            value = next(stream)
        except StopIteration as done:
            return done.value,steps
        if value is not None:
            raise AssertionError("unexpected yielded payload")


def same(value,expected):
    if type(value)!=type(expected) or value!=expected:
        raise AssertionError((value,expected))


def checks():
    rng = Random(410471)
    # Expand the entire known reachable set to calculate the answer without a queue.
    for n in range(2,14):
        arcs = [(i,j) for i in range(n) for j in rng.sample(range(n),rng.randrange(3))]
        edges,reverse = adjacency(n,arcs)
        for start in range(n):
            distance = {start:0}
            for d in range(1,n):
                new = {v for u,v in arcs if u in distance and v not in distance}
                if not new:
                    break
                distance.update(dict.fromkeys(new,d))
            for goal in range(n):
                expected = distance.get(goal,-1)
                same(bidirectional(edges,reverse,start,goal),expected)
                same(drain(partial(bfs,edges,start,goal))[0],expected)
                same(drain(partial(bfs,reverse,goal,start))[0],expected)

    for _ in range(100):
        a = tuple(sorted(rng.sample(range(-100,280),rng.randrange(300))))
        b = tuple(sorted(rng.sample(range(-100,280),rng.randrange(300))))
        expected = sum(x in b for x in a)
        same(hash_count(a,b),expected)
        same(drain(partial(merge_count,a,b))[0],expected)
        same(drain(partial(probe_count,a,b))[0],expected)
    for a,b in (((),()),((),(0,)),((3,),(-5,)),((1,),(1,))):
        same(drain(partial(merge_count,a,b))[0],hash_count(a,b))
        same(drain(partial(probe_count,a,b))[0],hash_count(a,b))

    pairs = [(b"",b""),(b"a",b""),(b"",b"ab"),(b"aaaaa",b"aaa"),
             (b"A"*STARTS,b"Z"),(b"A"*(2*STARTS),b"AAB")]
    token = b"a\0b\xffxyz"
    for i in range(-len(token)-1,len(token)+2):
        pairs.append((b"-"*(STARTS+i)+token+b"-"*(STARTS-i),token))
    for data,needle in pairs:
        for direction in (False,True):
            same(drain(partial(marker,data,needle,direction))[0],needle in data)


def sample(name,direct,factories,rng,repeats):
    expected = direct()
    methods = {"direct":lambda:(direct(),None)}
    methods.update((label,partial(drain,factory)) for label,factory in factories.items())
    counts = {}
    times = {label:[] for label in methods}
    for label,call in methods.items():
        answer,steps = call()
        same(answer,expected)
        counts[label] = steps
    for _ in range(repeats):
        order = list(methods)
        rng.shuffle(order)
        for label in order:
            call = methods[label]
            t0 = perf_counter_ns()
            answer,steps = call()
            elapsed = perf_counter_ns()-t0
            same(answer,expected)
            same(steps,counts[label])
            times[label].append(elapsed)
    return dict(name=name,answer=expected,steps=counts,samples_ns=times,
                median_ns={k:median(v) for k,v in times.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat",type=int,default=7)
    parser.add_argument("--json",action="store_true")
    args = parser.parse_args()
    if args.repeat<1:
        parser.error("repeat must be positive")
    checks()
    rng = Random(512371)
    results = [sample(*case,rng,args.repeat) for case in cases()]
    if args.json:
        print(json.dumps(dict(os=platform.system(),machine=platform.machine(),
                              python=platform.python_version(),repeat=args.repeat,
                              cases=results),indent=2))
    else:
        for r in results:
            parts = [f"{k} {t/1000:.1f} µs ({r['steps'][k]} calls)" if k!="direct" else
                     f"{k} {t/1000:.1f} µs" for k,t in r["median_ns"].items()]
            print(r["name"],r["answer"]," | ".join(parts))
        print("PASS independent checks and all complete-generator comparisons")


if __name__=="__main__":
    main()
