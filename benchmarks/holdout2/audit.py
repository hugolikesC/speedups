#!/usr/bin/env python3
"""Audit a second-holdout report. This runs no tested implementation."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import runpy
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
SCRIPT = "11c82dc1325f03c2888d092b6e465512eb3ecba2772167a01043b1e5bdce07ab"
LIBRARY = "fe0fd5bfb073bf3119f23a4026b015fd6fd5195b2841aacc07287d8a1c378da5"
ORIGINAL = "92a12577fbeafe384f860a27142f08d98874c6f1e1f08b1eff446ec176ae8da9"


def require(condition,what):
    if not condition:
        raise ValueError(what)


def file_hash(path,expected):
    require(sha256(path.read_bytes()).hexdigest()==expected,f"unexpected digest for {path.name}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rerun",type=Path,help="check a new run instead of the published bytes")
    p.add_argument("--source",type=Path,help="also check the local implementation file")
    p.add_argument("--csv",action="store_true",help="emit the verified raw timing table as CSV")
    args = p.parse_args()
    script = HERE/"sealed.py"
    file_hash(script,SCRIPT)
    path = args.rerun or HERE/"result.json"
    if not args.rerun:
        file_hash(path,ORIGINAL)
    if args.source:
        file_hash(args.source,LIBRARY)
    data = json.loads(path.read_bytes())
    require(data["test_sha256"]==SCRIPT and data["code_sha256"]==LIBRARY,"source identity")
    sealed = runpy.run_path(str(script))
    for k in ("data_seed","hash_seed","order_seed","warmup","trials"):
        require(data[k]==sealed[k.upper()],k)
    rng = Random(data["order_seed"])
    fixtures = list(sealed["fixtures"]())
    require(len(fixtures)==len(data["cases"]),"case count")
    raw = []
    total = saved = attempts = 0
    for case,(name,_,keys,position) in zip(data["cases"],fixtures):
        n,unique = len(keys),len(set(keys))
        require((name,n,unique,position)==(case["name"],case["inputs"],case["distinct"],
                case["projection"]),f"fixture metadata for {name}")
        require(sha256(repr(keys).encode()).hexdigest()==case["keys_digest"],f"keys for {name}")
        methods = ["direct","group","cache"]+(["factored"] if position is not None else [])+["adaptive"]
        require(set(methods)==set(case["methods"]),f"methods for {name}")
        draws = [order for timed,order in sealed["schedule"](methods,rng) if timed]
        rounds = case["rounds"]
        require([r["order"] for r in rounds]==draws and len(rounds)==data["trials"],"order")
        for m in methods:
            positions = Counter(r["order"].index(m) for r in rounds)
            expected = {i:len(rounds)//len(methods) for i in range(len(methods))}
            require(positions==expected,"position balance")
            samples = [r["samples"][m] for r in rounds]
            ns = [s["ns"] for s in samples]
            avoid = [s["avoided"] for s in samples]
            require(all(type(t) is int and t>0 for t in ns),"duration")
            require(all(type(v) is int and 0<=v<=n-unique for v in avoid),"call bounds")
            if m!="adaptive":
                require(set(avoid)==({0} if m in ("direct","factored") else {n-unique}),"baseline work")
            else:
                saved += sum(avoid)
                attempts += n*len(avoid)
            require(case["methods"][m]==dict(median_ns=median(ns),avoided=median(avoid),
                    min_avoided=min(avoid),max_avoided=max(avoid),
                    strategies=dict(Counter(s["strategy"] for s in samples))),"summary statistics")
        baseline = min(methods[:-1],key=lambda m:case["methods"][m]["median_ns"])
        require(baseline==case["best"],"fastest baseline")
        adaptive = case["methods"]["adaptive"]["median_ns"]
        for k,m in (("best",baseline),("direct","direct")):
            require(case[k+"_over_adaptive"]==case["methods"][m]["median_ns"]/adaptive,"ratio")
        for i,r in enumerate(rounds,1):
            require(set(r["samples"])==set(methods),"sample shape")
            for order,m in enumerate(r["order"],1):
                sample = r["samples"][m]
                raw.append((name,i,order,m,n,unique,sample["ns"],sample["avoided"],sample["strategy"]))
                total += n
    if args.csv:
        w = csv.writer(sys.stdout,lineterminator="\n")
        w.writerow(("case","trial","position","method","inputs","distinct","elapsed_ns","avoided","strategy"))
        w.writerows(raw)
    else:
        print(f"PASS {len(fixtures)} cases, {len(raw)} measured batches, {total} output positions")
        print(f"Adaptive calls saved {saved} of {attempts}")
        for m in ("direct","group","cache","adaptive"):
            value = sum(c["methods"][m]["median_ns"] for c in data["cases"])
            print(f"{m} sum of batch medians {value/1e6:.6f} ms")


if __name__ == "__main__":
    try:
        main()
    except (ValueError,KeyError,TypeError) as exc:
        raise SystemExit(f"Audit failed. {exc}")
