"""Supplemental allocation and retention probes for incremental views."""

import argparse
from array import array
import csv
import gc
from importlib.util import module_from_spec, spec_from_file_location
from itertools import repeat
from pathlib import Path
import sys
import tracemalloc

if __package__:
    from .bounded import run as bounded
else:
    from bounded import run as bounded


KINDS = ("once", "churn", "retired", "drain", "hot")
POLICIES = ("direct", "flush", "validate", "indexed")
POINTS = ("quarter_B", "half_B", "full_B", "reset_B", "next_B", "released_B")


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--controls", type=Path,
                        default=Path(__file__).resolve().parents[1] / "controls.py",
                        help="path to the public controls.py")
    parser.add_argument("--size", type=int, default=8192, help="records per stream")
    args = parser.parse_args()
    if args.size < 32 or args.size % 4:
        parser.error("size must be at least 32 and divisible by four")
    return args


def methods(path):
    spec = spec_from_file_location("space_controls", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return {name: module.CONTROLS[name] for name in POLICIES} | {"bounded": bounded}


# Use Boolean singletons so evaluation never allocates the answer payload.
def eligible(request, read):
    return read("open") == 1 and read("hold/" + request) is None


def occupied(request, read):
    slot = read("head")
    return type(slot) is str and read(slot) == 1


def present(request, read):
    return read(request) == 1


def stream(kind, size):
    """Build an invented dispatch queue and empty checkpoints before tracing."""
    initial = {"open": 1}
    frames, marks = [], []
    evaluate = {"churn": occupied, "retired": present}.get(kind, eligible)
    for i in range(size):
        ticket = f"job-{i:06d}"
        if kind == "once":
            frames.append(({}, [ticket]))
        elif kind == "churn":
            frames.append(({"head": ticket, ticket: 1}, ["current"]))
            frames.append(({"head": None, ticket: None}, ["current"]))
        elif kind == "retired":
            frames.append(({ticket: 1}, [ticket]))
            frames.append(({ticket: None}, []))
        elif kind == "drain":
            initial[ticket] = 1
            frames.append(({ticket: None}, ["desk"]))
        elif kind == "hot":
            frames.append(({"clock": i % 2}, [f"desk-{i % 32:02d}"]))
        else:
            raise ValueError(kind)
        if i + 1 in (size // 4, size // 2, size):
            frames.append(({}, []))
            marks.append(len(frames))
    for edit in ({"open": None}, {"clock": 2}):
        frames.append((edit, []))
        marks.append(len(frames))
    return evaluate, initial, frames, marks


def peak(method, evaluate, initial, frames):
    """High-water allocation for the full run, with no sampling during it."""
    source = iter(frames)
    gc.collect()
    tracemalloc.start(1)
    try:
        for row in method(evaluate, initial, source):
            del row
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def lifetime(method, evaluate, initial, frames, marks):
    """A separate replay samples current allocation after empty yields and GC."""
    source = iter(frames)
    steps = iter([(i, repeat(None, stop - start))
                  for i, (start, stop) in enumerate(zip([0] + marks, marks))])
    # Fixed storage keeps previously sampled byte counts off the traced heap.
    points = array("Q", [0]) * len(POINTS)
    gc.collect()
    tracemalloc.start(1)
    try:
        it = method(evaluate, initial, source)
        for index, advance in steps:
            for _ in advance:
                next(it)
            gc.collect()
            points[index] = tracemalloc.get_traced_memory()[0]
        if next(it, None) is not None:
            raise AssertionError("unexpected extra frame")
        del it
        gc.collect()
        points[-1] = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    return points


def main():
    args = arguments(__doc__)
    if tracemalloc.is_tracing():
        raise RuntimeError("Run in a fresh interpreter without an existing trace")
    policies = methods(args.controls)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["stream", "records", "frames", "requests", "method", "peak_B", *POINTS])
    for kind in KINDS:
        evaluate, initial, frames, marks = stream(kind, args.size)
        requests = sum(len(ids) for _, ids in frames)
        fn, small, warm, _ = stream(kind, 32)
        for name, method in policies.items():
            for output in method(fn, small, iter(warm)):
                del output
            high = peak(method, evaluate, initial, frames)
            held = lifetime(method, evaluate, initial, frames, marks)
            writer.writerow([kind, args.size, len(frames), requests, name, high, *held])
        del frames, initial


if __name__ == "__main__":
    main()
