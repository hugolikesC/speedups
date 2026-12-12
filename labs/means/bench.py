#!/usr/bin/env python3
"""Measure three integer AGM kernels on the same deterministic input pairs."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import mean

METHODS = ("9", "10", "full")


def measurement(exe, src, dst, bits, shift, method, limit):
    t0 = perf_counter()
    info = mean.stage(exe, src, dst, bits=bits, shift=shift, start=0, stop=160,
                      mode=method, limit=limit)
    info["wall_s"] = perf_counter()-t0
    mean.require(info["converged"], "incomplete solve")
    info["sha256"] = mean.digest(dst)
    with dst.open("rb") as data:
        u = int.from_bytes(data.read(bits//8), "little")
    return info, u


def paired(exe, folder, bits, shift, limit, seed, trial):
    src = folder/"input"
    mean.synthetic(src, bits, seed)
    results, values = {}, {}
    order = list(METHODS)
    offset = trial % len(order)
    order = order[offset:]+order[:offset]
    if (trial//len(order))%2:
        order.reverse()
    for mode in order:
        results[mode], values[mode] = measurement(
            exe, src, folder/"output", bits, shift, mode, limit)
    mean.require(results["9"]["sha256"] == results["10"]["sha256"] and
                 results["9"]["round"] == results["10"]["round"],
                 "upper kernels disagree")
    mean.require(abs(values["9"]-values["full"]) < 2*mean.ERROR,
                 "mean enclosures are disjoint")
    return dict(bits=bits, shift=shift, seed=seed, order=order, measurements=results)


def summarize(records):
    def wins(metric, base, test):
        return sum(r["measurements"][test][metric] < r["measurements"][base][metric]
                   for r in records)

    def mids(metric, mode):
        return median(r["measurements"][mode][metric] for r in records)

    def ratio(metric, base, test):
        pairs = [(r["measurements"][base][metric], r["measurements"][test][metric])
                 for r in records]
        return median(a/b for a,b in pairs) if all(b > 0 for a,b in pairs) else None

    return dict(bits=records[0]["bits"], repeat=len(records),
                smaller_9={"product_than_10": wins("product_s", "10", "9"),
                           "cpu_than_10": wins("cpu_s", "10", "9"),
                           "cpu_than_full": wins("cpu_s", "full", "9")},
                median={m: {key: mids(key, m) for key in (
                    "cpu_s", "product_s", "root_s", "wall_s", "tracked_bytes", "rss_bytes")}
                        for m in METHODS},
                paired_ratios={"product_10_over_9": ratio("product_s", "10", "9"),
                               "cpu_10_over_9": ratio("cpu_s", "10", "9"),
                               "cpu_full_over_9": ratio("cpu_s", "full", "9"),
                               "wall_full_over_9": ratio("wall_s", "full", "9"),
                               "bytes_full_over_9": ratio("tracked_bytes", "full", "9")})


def table(report):
    def factor(r):
        return f"{r:.3f}×" if r is not None else "n/a"
    print("Bits | CPU 9 (ms) | CPU 10 (ms) | CPU full (ms) | Product 10/9 | CPU 10/9 | CPU full/9 | Peak bytes 9 | Peak bytes full")
    print("---:|---:|---:|---:|---:|---:|---:|---:|---:")
    for row in report["summary"]:
        m = row["median"]
        ratios = row["paired_ratios"]
        cells = ([f"{row['bits']:,}"] + [f"{1000*m[k]['cpu_s']:.3f}" for k in METHODS]
                 + [factor(ratios[k]) for k in ("product_10_over_9","cpu_10_over_9","cpu_full_over_9")]
                 + [f"{int(m[k]['tracked_bytes']):,}" for k in ("9", "full")])
        print(" | ".join(cells))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bits", nargs="+", type=int, default=[12288,49152,196608,786432])
    p.add_argument("--shift", type=int, default=1048579)
    p.add_argument("--repeat", type=int, default=18)
    p.add_argument("--seed", type=int, default=1907)
    p.add_argument("--limit", type=int, default=mean.DEFAULT_LIMIT)
    p.add_argument("--engine", type=Path)
    p.add_argument("--json", action="store_true", help="include individual paired samples")
    p.add_argument("--report", type=Path, help="format an existing JSON result")
    p.add_argument("--quick", action="store_true", help="use two tiny grids and three repeats")
    opts = p.parse_args()
    if opts.report:
        table(json.loads(opts.report.read_bytes()))
        return
    if opts.quick:
        opts.bits,opts.repeat = [12288,49152],3
    if opts.repeat < 1:
        p.error("repeat must be positive")
    with TemporaryDirectory(prefix="mean-bench-") as tmp:
        root = Path(tmp)
        started = perf_counter()
        exe = opts.engine.resolve() if opts.engine else mean.build(root)
        build_s = None if opts.engine else perf_counter()-started
        summary = []
        samples = []
        for bits in opts.bits:
            mean.parameters(bits, opts.shift, "9", opts.limit)
            current = [paired(exe,root,bits,opts.shift,opts.limit,opts.seed+i,i)
                       for i in range(opts.repeat)]
            summary.append(summarize(current))
            samples.extend(current)
            if opts.json:
                print("verified", bits, "bits", file=sys.stderr, flush=True)
    report = dict(schema=1, os=platform.system(), machine=platform.machine(),
                  python=platform.python_version(), tracked_limit=opts.limit, build_s=build_s,
                  summary=summary, samples=samples)
    if opts.json:
        print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))
    else:
        table(report)


if __name__ == "__main__":
    main()
