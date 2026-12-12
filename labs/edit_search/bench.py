#!/usr/bin/env python3
"""Build and query matched synthetic catalogs with three exact methods."""
import argparse
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import struct
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from edit_search import Catalog, Engine, Stats, build

METHODS = ("plain","scan","auto")
ORDERS = tuple(permutations(METHODS))
# name, corpus size, number of queries, indexed radius, query type
CASES = [
    ("tiny",64,32,2,"within"),
    ("spellings",32768,128,1,"within"),
    ("products",40960,128,2,"within"),
    ("nearest",40960,96,2,"nearest"),
    ("misses",8192,32,2,"nearest"),
    ("shared",8192,64,2,"within"),
]


def fixture(case, seed):
    name,n,q,k,kind = case
    rng = Random(seed)
    alphabet = "abcdefgijklmnpqrstuvwxyz"
    first = ["Atra","Nero","Savo","Mila","Taro","Bela","Riva","Filo",
             "Kora","Pela","Ami","Tala","Rizo","Zeno","Šela","Léon"]
    noun = ["desk lamp","tote bag","mug","water bottle","bike light","notebook",
            "storage bin","wool scarf","usb cable","fruit bowl","hand towel","case"]
    color = ["sage","blue","ivory","olive","red","mulberry","teal","white","silver"]
    def word():
        if name == "spellings":
            return "".join(rng.choice(alphabet)+rng.choice("aaeeioué")+
                           rng.choice(("","r","s","n","l","t","nd"))
                           for _ in range(rng.randrange(2,6)))
        if name == "shared":
            return "basic item "+"".join(rng.choices(alphabet,k=7))
        return (rng.choice(first)+" "+rng.choice(noun)+" "+rng.choice(color)
                +" "+str(rng.randrange(1000,10000)))

    items = []
    for i in range(n):
        items.append(items[i-1] if i and i%31==0 else word())

    def typo(s):
        p = rng.randrange(len(s))
        c = rng.choice(alphabet)
        op = rng.randrange(3)
        return s[:p]+(c if op!=1 else "")+s[p+(op!=2):]

    queries = []
    for i in range(q):
        s = rng.choice(items)
        if name == "misses" or (name == "nearest" and i%8==0):
            s = "Nova glass vase copper "+str(rng.randrange(1000,10000))
        else:
            for _ in range(0 if i%8==0 else 1+(i%k)):
                s = s[:11]+typo(s[11:]) if name=="shared" else typo(s)
        queries.append(s)
    return tuple(items),tuple(queries)


def checksum(items,queries):
    h = sha256()
    for word in items+queries:
        data = word.encode("utf-8")
        h.update(struct.pack("<I",len(data)))
        h.update(data)
    return h.hexdigest()


def trial(engine,items,queries,k,kind,method):
    before = perf_counter_ns()
    cat = Catalog(items,indexed_radius=k if method=="auto" else None,engine=engine)
    built = perf_counter_ns()
    with cat:
        if kind=="within":
            run = lambda q:cat.within(q,k,method=method)
        else:
            run = lambda q:cat.nearest(q,method=method)
        # Time construction through completion of a first batch continuously.
        # Repeat every request on the same catalog for the warmed measurement.
        cold = [run(queries[0])]
        once = perf_counter_ns()
        cold.extend(run(q) for q in queries[1:])
        ready = perf_counter_ns()
        results = [run(q) for q in queries]
        finish = perf_counter_ns()
        if results != cold:
            raise RuntimeError("repeat produced a different result")
        timings = dict(build_ns=built-before,first_ns=once-built,
                       build_and_one_ns=once-before,batch_ns=finish-ready,
                       build_and_batch_ns=ready-before)
        stats = dict(zip(Stats._fields,map(sum,zip(*(r.stats for r in results)))))
        answers = tuple(r.matches for r in results)
        meta = dict(counts=stats,index_bytes=cat.index_bytes,
                    returned=sum(map(len,answers)),nonempty=sum(map(bool,answers)))
    return timings,meta,answers


def measure(engine,case,seed,repeat):
    name,n,q,k,kind = case
    items,queries = fixture(case,seed)
    details = {m:[] for m in METHODS}
    shared = {}
    reference = None
    for j in range(repeat):
        for method in ORDERS[j%len(ORDERS)]:
            times,meta,answers = trial(engine,items,queries,k,kind,method)
            if reference is None:
                reference = answers
            if answers != reference or shared.setdefault(method,meta)!=meta:
                raise RuntimeError(f"mismatch in {name} with {method}")
            details[method].append(times)
    digest = sha256()
    for hits in reference:
        digest.update(struct.pack("<I",len(hits)))
        for hit in hits:
            digest.update(struct.pack("<II",hit.index,hit.distance))
    result = {}
    for m in METHODS:
        samples = details[m]
        medians = {key:median(t[key] for t in samples) for key in samples[0]}
        result[m] = dict(**shared[m],medians=medians,samples=samples)
    return dict(name=name,entries=n,queries=q,indexed_radius=k,operation=kind,
                input_sha256=checksum(items,queries),matches_sha256=digest.hexdigest(),
                methods=result)


def table(report):
    print("Case | Method | Build ms | Build + one ms | Warm batch ms | Build + batch ms | Candidates | Scored | Fallbacks")
    print("---|---|---:|---:|---:|---:|---:|---:|---:")
    for case in report["cases"]:
        for method in METHODS:
            m = case["methods"][method]
            timing = m["medians"]
            cols = [f"{timing[key]/1e6:.3f}" for key in
                    ("build_ns","build_and_one_ns","batch_ns","build_and_batch_ns")]
            stats = [f"{m['counts'][key]:,}" for key in ("candidates","scored","fallback")]
            print(" | ".join([case["name"],method]+cols+stats))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--repeat",type=int,default=6)
    parser.add_argument("--seed",type=int,default=77061)
    parser.add_argument("--cases",nargs="+",choices=[c[0] for c in CASES])
    parser.add_argument("--library",type=Path)
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--report",type=Path)
    opts = parser.parse_args()
    if opts.report:
        table(json.loads(opts.report.read_bytes()))
        return
    if opts.repeat < 1:
        parser.error("repeat must be positive")
    cases = CASES
    if opts.cases:
        cases = [c for c in cases if c[0] in opts.cases]
    if opts.quick:
        cases = [(name,min(n,2048),min(q,16),k,kind) for name,n,q,k,kind in cases]
        opts.repeat = 2
    with TemporaryDirectory(prefix="edit-bench-") as tmp:
        t0 = perf_counter_ns()
        library = opts.library or build(tmp)
        t1 = perf_counter_ns()
        engine = Engine(library)
        t2 = perf_counter_ns()
        results = []
        for case in cases:
            result = measure(engine,case,opts.seed,opts.repeat)
            results.append(result)
            if opts.json:
                print("verified",case[0],file=sys.stderr,flush=True)
    record = dict(schema=1,os=platform.system(),machine=platform.machine(),
                  python=platform.python_version(),seed=opts.seed,repeat=opts.repeat,
                  build_library_ns=None if opts.library else t1-t0,load_library_ns=t2-t1,
                  orders=ORDERS,cases=results)
    if opts.json:
        print(json.dumps(record,sort_keys=True,indent=2,allow_nan=False))
    else:
        table(record)


if __name__=="__main__":
    main()
