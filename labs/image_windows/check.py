#!/usr/bin/env python3
"""Differential checks for exact sliding rectangular extrema."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import nullcontext
from random import Random

if __package__:
    from .native import compiler, temporary_backend
    from .windows import Extrema, extrema, iter_extrema, packed_u8
else:
    from native import compiler, temporary_backend
    from windows import Extrema, extrema, iter_extrema, packed_u8


def direct(rows, height, width, border="valid", anchor=None, fill=0):
    """Visit every requested pixel, including explicit repeated edge pixels."""
    h, w = len(rows), len(rows[0])
    if border == "valid":
        nr, nc = h - height + 1, w - width + 1
        ay = ax = 0
    else:
        nr, nc = h, w
        ay, ax = anchor if anchor is not None else (height // 2, width // 2)
    a, b = [], []
    for y in range(nr):
        lo, hi = [], []
        for x in range(nc):
            values = []
            for i in range(y-ay, y-ay+height):
                for j in range(x-ax, x-ax+width):
                    if 0 <= i < h and 0 <= j < w:
                        values.append(rows[i][j])
                    elif border == "constant":
                        values.append(fill)
                    elif border == "edge":
                        values.append(rows[max(0, min(h-1, i))][max(0, min(w-1, j))])
                    else:
                        raise AssertionError("oracle window out of range")
            lo.append(min(values))
            hi.append(max(values))
        a.append(lo)
        b.append(hi)
    return Extrema(a, b)


def check_valid(rows, height, width, native):
    nr, nc = len(rows), len(rows[0])
    raw = b"".join(bytes(row) for row in rows)
    expected = direct(rows, height, width)
    assert extrema(rows, height, width) == expected
    p = packed_u8(raw, nr, nc, height, width)
    assert p.as_rows() == expected
    assert p.rows == nr - height + 1 and p.cols == nc - width + 1
    # Force many narrow tiles, exercising internal overlap and a short tail.
    assert packed_u8(bytearray(raw), nr, nc, height, width, tile_pixels=1) == p
    if native is not None:
        assert native.apply(raw, nr, nc, height, width) == p
        assert native.apply(bytearray(raw), nr, nc, height, width, method="direct") == p
        assert native.apply(raw, nr, nc, height, width, method="separable") == p
        assert native.apply(raw, nr, nc, height, width, method="doubling") == p


def check_buffers(native, rng):
    tests = 0
    for nr in range(1, 9):
        for nc in range(1, 10):
            rows = [bytes(rng.randrange(256) for _ in range(nc)) for _ in range(nr)]
            for height in range(1, nr+1):
                for width in range(1, nc+1):
                    check_valid(rows, height, width, native)
                    tests += 1
    for _ in range(70):
        nr, nc = rng.randint(1, 31), rng.randint(1, 37)
        h, w = rng.randint(1, nr), rng.randint(1, nc)
        rows = [[rng.randrange(256) for _ in range(nc)] for _ in range(nr)]
        check_valid(rows, h, w, native)
        tests += 1
    for f in (lambda i,j: 0, lambda i,j: 255, lambda i,j: ((i ^ j) & 1) * 255,
              lambda i,j: (i * 37 + j) & 255, lambda i,j: 255 if j == 0 else 0,
              lambda i,j: 255 if (i,j) == (7,18) else 0):
        rows = [[f(i,j) for j in range(37)] for i in range(24)]
        for h,w in ((1,1), (1,17), (13,1), (3,3), (6,7), (7,9), (24,37), (23,35)):
            check_valid(rows, h, w, native)
            tests += 1
    return tests


def check_borders(rng):
    tests = 0
    for _ in range(48):
        nr = rng.randint(1, 7)
        nc = rng.randint(1, 8)
        h = rng.randint(1, 9)
        w = rng.randint(1, 9)
        samples = (-2**150, -9, -2.5, 0, 1, 0.75, 17, 2**150)
        rows = [[rng.choice(samples) for _ in range(nc)] for _ in range(nr)]
        assert extrema(rows, nr, nc) == direct(rows, nr, nc)
        for border in ("edge", "constant"):
            for anchor in (None, (0,0), (h-1,w-1), (rng.randrange(h),rng.randrange(w))):
                fill = rng.choice((-2**160, 2**160, -1))
                expected = direct(rows, h, w, border, anchor, fill)
                got = extrema((iter(r) for r in rows), h, w, border=border, anchor=anchor, fill=fill)
                assert got == expected, (nr,nc,h,w,border,anchor)
                tests += 1
    # A huge centered footprint is clipped without allocating an oversized pad.
    assert extrema([[3, 2], [-5, 9]], 10**9, 10**9, border="edge") == (
        [[-5, -5], [-5, -5]], [[9, 9], [9, 9]])
    assert extrema([[2]], 10**9, 10**9, border="constant", fill=6) == ([[2]], [[6]])
    return tests + 2


def check_streaming():
    seen = []
    def source():
        for i in range(10):
            seen.append(i)
            yield [i, i+1, i-1]
    stream = iter_extrema(source(), 4, 2)
    assert next(stream) == ([0,-1],[4,4])
    assert seen == [0,1,2,3]
    assert next(stream) == ([1,0],[5,5])
    assert seen == [0,1,2,3,4]
    assert len(list(stream)) == 5
    assert seen == list(range(10))


def reject(error, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except error:
        return
    raise AssertionError(fn.__name__)


def check_invalid(native):
    for source in ([], [[]], [[1,2],[1]], [[float("nan")]]):
        reject(ValueError, extrema, source, 1, 1)
    for h,w in ((0,1), (1,-2), (2,1), (1,2)):
        reject(ValueError, extrema, [[1]], h, w)
    reject(ValueError, extrema, [[1]], 1, 1, border="other")
    reject(ValueError, extrema, [[1]], 1, 1, anchor=(0,0))
    reject(ValueError, extrema, [[1]], 1, 1, border="edge", anchor=(0,1))
    reject(ValueError, extrema, [[1]], 1, 1, border="constant", fill=float("nan"))
    reject(TypeError, extrema, [[1]], 1, True)
    reject(ValueError, packed_u8, b"\x00", 1, 1, 1, 1, tile_pixels=0)
    methods = [packed_u8] + ([native.apply] if native else [])
    for fn in methods:
        reject(ValueError, fn, b"\x00", 1, 2, 1, 1)
        reject(ValueError, fn, b"\x00", 1, 1, 0, 1)
        reject(ValueError, fn, b"\x00", 1, 1, 1, 2)
        reject(TypeError, fn, [7], 1, 1, 1, 1)
    if native is not None:
        reject(ValueError, native.apply, b"\x00", 1, 1, 1, 1, method="unknown")


def main():
    if not __debug__:
        raise SystemExit("Run without -O so assertions are enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", choices=("auto", "off", "required"), default="auto")
    args = parser.parse_args()
    enabled = args.native == "required" or (
        args.native == "auto" and sys.platform in ("darwin", "linux") and bool(compiler()))
    rng = Random(43001)
    with temporary_backend() if enabled else nullcontext(None) as native:
        buffers = check_buffers(native, rng)
        borders = check_borders(rng)
        check_streaming()
        check_invalid(native)
    print(json.dumps(dict(status="passed", valid_cases=buffers, padded_cases=borders,
                          native=enabled, stream_and_input_checks=True),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
