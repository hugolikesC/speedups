"""Repeat nested calculations on demand after receiving input edits."""
from __future__ import annotations

from pathlib import Path
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sequence_trials as trials

direct = trials.module(HERE, "direct.py")
DIRECT = {"Memo": direct.Memo, "Slots": direct.Slots}
SEEDS = {"development": (753469,), "test": (613939, 928817)}
BLOCKS = 1


def signature(sample):
    initial, count, compute, frames = sample
    return trials.digest(ascii((initial, count, frames)).encode("ascii"))


def compare(outputs, expected, where):
    trials.need(len(outputs) == len(expected), (where, "frame count"))
    for frame, (a, b) in enumerate(zip(outputs, expected)):
        trials.need(type(a) is tuple and len(a) == len(b)
                    and all(type(x) is type(y) and x == y for x, y in zip(a, b)),
                    (where, frame, "answer"))


def timed(build, sample):
    initial, count, compute, frames = sample
    start = perf_counter_ns()
    engine = build(initial, count, compute)
    replies = [engine.apply(changes, requests) for changes, requests in frames]
    del engine
    return perf_counter_ns() - start, replies


def count_calls(build, sample, expected):
    initial, count, compute, frames = sample
    calls = 0

    def counted(q, read, ask):
        nonlocal calls
        calls += 1
        return compute(q, read, ask)

    engine = build(initial, count, counted)
    outputs = [engine.apply(edits, requests) for edits, requests in frames]
    compare(outputs, expected, "counted")
    return calls


def prepare(sample, builds):
    original = signature(sample)
    expected = trials.module(HERE, "H/audit.py").validate_workload(sample)
    initial, count, compute, frames = sample
    info = dict(inputs=len(initial), questions=count, frames=len(frames),
                requests=sum(len(req) for edits, req in frames),
                writes=sum(len(edits) for edits, req in frames),
                input_sha256=original, output_sha256=trials.digest(ascii(expected).encode("ascii")))
    info["calls"] = {name: count_calls(factory, sample, expected) for name, factory in builds.items()}
    trials.need(info["calls"]["Memo"] == info["calls"]["Slots"], "direct call counts differ")
    trials.need(signature(sample) == original, "inputs changed")
    return info, expected


if __name__ == "__main__":
    trials.main(sys.modules[__name__])
