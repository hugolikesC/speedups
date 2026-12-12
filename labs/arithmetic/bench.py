#!/usr/bin/env python3
"""Compare bounded operations with exact direct baselines on the same fixtures."""
import argparse
import json
from math import isfinite
import platform

if __package__:
    from .check import MODULES, implementations
else:
    from check import MODULES, implementations


def benchmark(quick=True, only=None, native=False):
    if not __debug__:
        raise RuntimeError("Run without -O so timing fixtures are checked")
    rows = []
    for family,mod in implementations(only,native).items():
        for r in mod.bench(quick=quick):
            a,b = r["base_ns"],r["fast_ns"]
            if not (a>0 and b>0 and isfinite(a) and isfinite(b)):
                raise ArithmeticError(f"bad timing for {r['name']}, try --full")
            rows.append({"family":family,**r,"speedup":a/b})
    return {"mode":"quick" if quick else "full", "clock":"process CPU",
            "units":"nanoseconds per operation", "machine":platform.machine(),
            "python":platform.python_implementation()+" "+platform.python_version(),
            "system":platform.system(), "rows":rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true",help="larger inputs and longer trials")
    parser.add_argument("--native",action="store_true",help="also time C11/GMP after compiling it")
    parser.add_argument("--only",choices=[*MODULES,"native","mod-c"],help="select a single family")
    parser.add_argument("--json",action="store_true",help="print a machine-readable report")
    opts = parser.parse_args()
    report = benchmark(not opts.full,opts.only,opts.native)
    if opts.json:
        print(json.dumps(report,sort_keys=True))
        return
    print(report["python"],report["system"],report["machine"],report["mode"],report["clock"])
    print(f"{'family':9} {'bits':>8} {'baseline ns':>12} {'bounded ns':>12} {'ratio':>10}  workload")
    for r in report["rows"]:
        label = r["name"] + (" / " + r["case"] if r.get("case") else "")
        print(f"{r['family']:9} {r['bits']:8,d} {r['base_ns']:12,.0f} {r['fast_ns']:12,.0f} "
              f"{r['speedup']:9.2f}x  {label}")
    print("Ratio is baseline CPU time divided by bounded CPU time. Below 1x means slower.")


if __name__ == "__main__":
    main()
