"""Paired synthetic encoder controls. Only compile trusted input source."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import platform
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import build, oracle


def streams():
    for label, width, scalar in (
        ("eight", 8, lambda t, i: (i + t) % 10),
        ("digit", 256, lambda t, i: (i + t) % 10),
        ("triple", 256, lambda t, i: 100 + (i + t) % 900),
        ("wide", 256, lambda t, i: (-1 if i % 2 else 1) * (10**17 + 31*t + i)),
        ("resize", 256, lambda t, i: 9 + (i + t) % 2),
        ("varied", 256, lambda t, i: (i + t - 80) * 10**((i + 3*t) % 15)),
        ("equal", 256, lambda t, i: 10000 + i),
        ("mixed", 256, lambda t, i: (None, "abc", 100 + t, str(t // 4))[i % 4]),
    ):
        frames = [tuple(scalar(t, i) for i in range(width)) for t in range(32)]
        yield label, frames
    values = [10000 + i for i in range(256)]
    frames = []
    for t in range(32):
        values[37*t % len(values)] += 2000
        frames.append(tuple(values))
    yield "sparse", frames


def sample(make, names, frames, expected, loops):
    encode = make(names).encode
    for values, reply in zip(frames, expected, strict=True):
        if encode(values) != reply:
            raise AssertionError("wrong reply")
    start = perf_counter_ns()
    for _ in range(loops):
        for values in frames:
            result = encode(values)
    ns = perf_counter_ns() - start
    if result != expected[-1]:
        raise AssertionError("wrong last reply")
    return ns / (loops * len(frames))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="original native/rows.c")
    path = parser.parse_args().reference
    source = Path(__file__).with_name("rows.c")
    print(platform.python_version(), platform.machine())
    print("reference", sha256(path.read_bytes()).hexdigest())
    print("candidate", sha256(source.read_bytes()).hexdigest())
    with TemporaryDirectory() as temp:
        methods = (build(path, temp, "reference"), build(source, temp, "digits"))
        if type(methods[0](())) is type(methods[1](())):
            raise RuntimeError("expected distinct extensions")
        print("stream   old ns/frame   new ns/frame   old/new")
        for label, frames in streams():
            width = len(frames[0])
            names = tuple(f"key-{73*i % width:03d}" for i in range(width))
            expected = [oracle(names, f) for f in frames]
            loops = 131072 // (width * len(frames))
            times = [[], []]
            for trial in range(9):
                for j in ((0, 1) if trial % 2 else (1, 0)):
                    ns = sample(methods[j], names, frames, expected, loops)
                    if trial:
                        times[j].append(ns)
            old, new = map(median, times)
            print(f"{label:8s}{old:13.1f}{new:15.1f}{old/new:10.2f}")


if __name__ == "__main__":
    main()
