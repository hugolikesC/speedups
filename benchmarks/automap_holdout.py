#!/usr/bin/env python3
"""Holdout for AdaptiveMap. Use --json for raw samples or --report FILE to read them.

All seven functions are deterministic, consume exactly int, str or bytes and
return immutable results. Methods receive identical ordered values with fresh
key objects and no previous result cache. Timings include strategy setup and
result materialization. Input construction, validation and a separate counting
audit are outside the timed region. The default is two complete warm-ups and
eleven shuffled measured rounds per workload.
"""
import argparse
from collections import Counter
from datetime import date
from functools import cache
import json
from pathlib import Path
import platform
from random import Random
import re
from statistics import median
import sys
from time import perf_counter_ns
from unicodedata import normalize

root = Path(__file__).resolve().parents[1]
if (root / "speedups" / "adaptive.py").is_file():
    sys.path.insert(0, str(root))
from speedups.adaptive import AdaptiveMap

METHODS = ("map", "group", "cache", "adaptive")
DIGITS = re.compile(r"([0-9]+)")


def quarters(minutes):
    return (minutes+14)//15


def iso_week(day):
    year,week,_ = date.fromordinal(day).isocalendar()
    return 100*year+week


def stem(path):
    return path.rsplit("/",1)[-1].rsplit(".",1)[0]


def clean_title(text):
    return " ".join(normalize("NFKC",text).casefold().split())


def total(receipt):
    return sum(count*cents for count,cents in json.loads(receipt))


def sort_key(name):
    return tuple((1,int(s)) if i%2 else (0,s.casefold())
                 for i,s in enumerate(DIGITS.split(name)))


def workloads(seed):
    rng = Random(seed)

    def hot(n, population):
        return [rng.randrange(population) for _ in range(n)]

    def fresh(n):
        ids = list(range(10000,10000+n))
        rng.shuffle(ids)
        return ids

    def mixed(n, population, fresh_count):
        ids = hot(n-fresh_count,population)+fresh(fresh_count)
        rng.shuffle(ids)
        return ids

    def swatch(i):
        return ((i*1580131+907)%2**24).to_bytes(3,"big")

    def receipt(i):
        return f'[[2,{119+i}],[{i%5+1},340],[1,79],[3,120]]'.encode("ascii")

    yield "tiny-palette",bytes.hex,swatch,[3,4,7,1,6,8,9,2,0,5,3]
    yield "hot-palette",bytes.hex,swatch,hot(8192,24)
    yield "unique-durations",quarters,lambda i:i+1024,fresh(8192)
    yield "mixed-dates",iso_week,lambda i:i+730000,mixed(6144,96,1536)
    yield "stems-hot-to-unique",stem,lambda i:f"photos/{i%9}/trip.{i}.jpg",hot(2048,8)+fresh(4096)
    yield "titles-unique-to-hot",clean_title,lambda i:f"  Café  ＳÉRIE  {i}  🎞",fresh(2048)+hot(4096,16)
    yield "hot-receipts",total,receipt,hot(3072,32)
    yield "unique-receipts",total,receipt,fresh(3072)
    unique = fresh(1536)
    waves = hot(768,12)+unique[:768]+hot(768,12)+unique[768:]
    yield "receipt-waves",total,receipt,waves
    yield "mixed-sort",sort_key,lambda i:f"draft-{i%9}-page{i}-v{i%13}.txt",mixed(4096,192,2560)


def apply(method, fn, inputs):
    if method == "map":
        out = list(map(fn,inputs))
        return out,len(inputs),"map"
    if method == "group":
        by_key = dict.fromkeys(inputs)
        for key in by_key:
            by_key[key] = fn(key)
        return list(map(by_key.__getitem__,inputs)),len(by_key),"group"
    if method == "cache":
        memo = cache(fn)
        out = list(map(memo,inputs))
        return out,memo.cache_info().misses,"cache"
    mapper = AdaptiveMap(fn)
    out = mapper(inputs)
    return out,mapper.last.evaluations,mapper.last.strategy


def validate(method, out, expected, calls, distinct):
    if out!=expected:
        raise AssertionError(f"mismatch for {method}")
    if not distinct <= calls <= len(expected):
        raise AssertionError(f"invalid call count for {method}")
    if method != "adaptive" and calls != (len(expected) if method=="map" else distinct):
        raise AssertionError(f"baseline work mismatch for {method}")


def audit(method,fn,inputs,expected,distinct):
    # A counting wrapper changes execution cost, so use it only for an
    # independent audit of the counters. The timed workload uses fn directly.
    actual = 0
    def counted(item):
        nonlocal actual
        actual += 1
        return fn(item)
    out,calls,_ = apply(method,counted,inputs)
    validate(method,out,expected,calls,distinct)
    if actual != calls:
        raise AssertionError(f"reported {calls} evaluations, observed {actual}")


def measure(case, rng, trials, warmup):
    name,fn,key,ids = case
    original = [key(i) for i in ids]
    n,distinct = len(original),len(set(original))
    expected = list(map(fn,original))
    for m in METHODS:
        audit(m,fn,original,expected,distinct)
    rounds = []
    for j in range(warmup+trials):
        order = list(METHODS)
        rng.shuffle(order)
        current = {}
        for m in order:
            # Recreate equal values, including separate instances of repeated
            # strings and bytes. Avoid hashing the fresh inputs before timing.
            seq = [key(i) for i in ids]
            start = perf_counter_ns()
            out,calls,strategy = apply(m,fn,seq)
            elapsed = perf_counter_ns()-start
            validate(m,out,expected,calls,distinct)
            current[m] = dict(ns=elapsed,avoided=n-calls,strategy=strategy)
            del out,seq
        if j>=warmup:
            rounds.append(dict(order=order,samples=current))
    stats = {}
    for m in METHODS:
        samples = [r["samples"][m] for r in rounds]
        avoided = [s["avoided"] for s in samples]
        stats[m] = dict(median_ns=median(s["ns"] for s in samples),
                        avoided=median(avoided),min_avoided=min(avoided),max_avoided=max(avoided),
                        strategies=dict(Counter(s["strategy"] for s in samples)))
    best = min(METHODS[:-1],key=lambda m:stats[m]["median_ns"])
    adaptive = stats["adaptive"]["median_ns"]
    return dict(name=name,inputs=n,distinct=distinct,methods=stats,best_baseline=best,
                versus_best=stats[best]["median_ns"]/adaptive,
                versus_map=stats["map"]["median_ns"]/adaptive,rounds=rounds)


def table(report):
    print("Workload | Keys | Unique | Map µs | Group µs | Cache µs | Adaptive µs | Avoided | Best | Best / adaptive")
    print("---|---:|---:|---:|---:|---:|---:|---:|---:|---:")
    for case in report["cases"]:
        values = case["methods"]
        cells = [case["name"],str(case["inputs"]),str(case["distinct"])]
        cells += [f"{values[m]['median_ns']/1000:.2f}" for m in METHODS]
        cells += [f"{values['adaptive']['avoided']:g}",case["best_baseline"],
                  f"{case['versus_best']:.3f}×"]
        print(" | ".join(cells))
    cases = report["cases"]
    print()
    print("Adaptive median faster than direct map on",
          sum(c["versus_map"]>1 for c in cases),"of",len(cases),"workloads.")
    print("Adaptive losses against the fastest baseline include",
          ", ".join(c["name"] for c in cases if c["versus_best"]<1) or "none")
    print("Avoided counts are median calls saved per batch. A ratio above 1 favors AdaptiveMap.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=630491)
    p.add_argument("--trials",type=int,default=11)
    p.add_argument("--warmup",type=int,default=2)
    p.add_argument("--json",action="store_true")
    p.add_argument("--report",type=Path)
    args = p.parse_args()
    if args.report:
        table(json.loads(args.report.read_bytes()))
        return
    if args.trials<1 or args.warmup<0:
        p.error("use positive trial count and nonnegative warm-up")
    rng = Random(args.seed+1)
    result = dict(python=platform.python_version(),os=platform.system(),machine=platform.machine(),
                  seed=args.seed,trials=args.trials,warmup=args.warmup,
                  cases=[measure(case,rng,args.trials,args.warmup) for case in workloads(args.seed)])
    if args.json:
        print(json.dumps(result,sort_keys=True,allow_nan=False))
    else:
        table(result)


if __name__ == "__main__":
    main()
