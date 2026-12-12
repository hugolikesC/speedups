#!/usr/bin/env python3
"""Compare exact byte-plane filters including one-call and warm costs."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

if __package__:
    from .native import NativeU8, build, compiler
    from .windows import Planes, extrema, packed_u8
else:
    from native import NativeU8, build, compiler
    from windows import Planes, extrema, packed_u8


def rows_of(data, cols):
    return [data[i:i+cols] for i in range(0, len(data), cols)]


def direct(data, rows, cols, height, width):
    """Direct windows. Min and max use Python's built-in byte reductions."""
    nr, nc = rows-height+1, cols-width+1
    a, b = bytearray(), bytearray()
    source = rows_of(data, cols)
    for y in range(nr):
        band = source[y:y+height]
        for x in range(nc):
            block = b"".join(row[x:x+width] for row in band)
            a.append(min(block))
            b.append(max(block))
    return Planes(nr, nc, bytes(a), bytes(b))


def sliced(data, rows, cols, height, width):
    """A stronger separable baseline using byte slices and built-in reductions."""
    nr, nc = rows-height+1, cols-width+1
    source = rows_of(data, cols)
    if width == 1:
        a = b = source
    else:
        a, b = [], []
        for row in source:
            lo, hi = bytearray(), bytearray()
            for x in range(nc):
                part = row[x:x+width]
                lo.append(min(part))
                hi.append(max(part))
            a.append(lo)
            b.append(hi)
    if height == 1:
        return Planes(nr, nc, b"".join(a), b"".join(b))
    columns_a = [bytes(col) for col in zip(*a)]
    columns_b = [bytes(col) for col in zip(*b)]
    out_a = bytearray()
    out_b = bytearray()
    for y in range(nr):
        end = y + height
        for col in columns_a:
            out_a.append(min(col[y:end]))
        for col in columns_b:
            out_b.append(max(col[y:end]))
    return Planes(nr, nc, bytes(out_a), bytes(out_b))


def queued(data, rows, cols, height, width):
    """Include splitting and repacking the input/output in the measured work."""
    a, b = extrema(rows_of(data, cols), height, width)
    return Planes(rows-height+1, cols-width+1,
                  b"".join(map(bytes, a)), b"".join(map(bytes, b)))


def timed(fn, batch):
    t = time.perf_counter_ns()
    c = time.process_time_ns()
    for _ in range(batch):
        result = fn()
    cpu = time.process_time_ns() - c
    wall = time.perf_counter_ns() - t
    return result, cpu // batch, wall // batch


def compare(data, rows, cols, height, width, repeats, native, include_rows):
    values = data, rows, cols, height, width
    methods = {}
    if include_rows:
        methods.update(direct=lambda: direct(*values),
                       sliced=lambda: sliced(*values),
                       deque=lambda: queued(*values))
    methods["packed"] = lambda: packed_u8(*values)
    if native:
        methods["c_direct"] = lambda: native.apply(*values, method="direct")
        methods["c_separable"] = lambda: native.apply(*values, method="separable")
        methods["c_blocks"] = lambda: native.apply(*values)
        methods["c_doubling"] = lambda: native.apply(*values, method="doubling")
    stats = {}
    expected = None
    # All methods consume and produce packed byte buffers, even the Python
    # row methods. The first call per case is kept separate from the medians.
    for name, fn in methods.items():
        value, cpu, wall = timed(fn, 1)
        if expected is None:
            expected = value
        if value != expected:
            raise AssertionError((rows,cols,height,width,name,"first call mismatch"))
        batch = min(512, max(1, 5_000_000 // max(1, cpu)))
        stats[name] = dict(first_wall_ns=wall, first_cpu_ns=cpu, batch=batch,
                           wall_ns=[], cpu_ns=[])
    names = list(methods)
    for rep in range(repeats):
        split = rep % len(names)
        for name in names[split:]+names[:split]:
            item = stats[name]
            value, cpu, wall = timed(methods[name], item["batch"])
            if value != expected:
                raise AssertionError((height, width, name, "timed mismatch"))
            item["cpu_ns"].append(cpu)
            item["wall_ns"].append(wall)
    for item in stats.values():
        for kind in ("wall", "cpu"):
            item[kind+"_median_ns"] = int(statistics.median(item[kind+"_ns"]))
    ratios = {}
    pairs = []
    if include_rows:
        pairs += [("direct", "deque"), ("sliced", "deque"), ("sliced", "packed"),
                  ("direct", "packed"), ("deque", "packed")]
    if native:
        pairs += [("c_separable", "c_blocks"), ("c_direct", "c_blocks"),
                  ("packed", "c_blocks"), ("c_direct", "packed"),
                  ("c_separable", "c_doubling"), ("c_blocks", "c_doubling"),
                  ("packed", "c_doubling")]
    for a,b in pairs:
        ratios[a + "_over_" + b] = round(
            stats[a]["wall_median_ns"] / max(1, stats[b]["wall_median_ns"]), 4)
    return dict(rows=rows, cols=cols, height=height, width=width,
                output_pixels=len(expected.minimum), samples=stats,
                median_wall_ratios=ratios)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", choices=("auto", "off", "required"), default="auto")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    enabled = args.native == "required" or (
        args.native == "auto" and sys.platform in ("darwin", "linux") and bool(compiler()))
    result = dict(python=platform.python_implementation(), version=platform.python_version(),
                  machine=platform.machine(), seed=2550017, quick=args.quick,
                  repeats=args.repeats, native=enabled, cases=[])
    rng = Random(result["seed"])
    nr,nc = (48,72) if args.quick else (120,192)
    small = rng.randbytes(nr * nc)
    windows = [(1,1), (3,3), (15,15)]
    if not args.quick:
        windows += [(9,49), (63,63)]
    with TemporaryDirectory() as folder:
        native = None
        if enabled:
            target = Path(folder) / "windows_u8.so"
            start = time.perf_counter_ns()
            build(target)
            result["compile_wall_ns"] = time.perf_counter_ns() - start
            start = time.perf_counter_ns()
            native = NativeU8(target)
            result["load_wall_ns"] = time.perf_counter_ns() - start
        for h,w in windows:
            result["cases"].append(compare(small,nr,nc,h,w,args.repeats,native,True))
        if native and not args.quick:
            nr, nc = 384, 640
            large = rng.randbytes(nr * nc)
            for h,w in ((3,3),(63,63)):
                result["cases"].append(compare(large,nr,nc,h,w,args.repeats,native,False))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
