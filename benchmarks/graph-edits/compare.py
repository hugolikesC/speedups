"""Evaluate a fixed calculation graph repeatedly after complete input edits."""
from __future__ import annotations

from pathlib import Path
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sequence_trials as trials

base = trials.module(HERE, "direct.py")
DIRECT = {"Full": base.Full, "Reachable": base.Reachable}
SEEDS = {"development": (408983,), "test": (512447, 809197)}
BLOCKS = 1


def signature(sample):
    initial, nodes, targets, frames = sample
    # The generator itself is pinned, and the output digest below separately
    # covers every frame. Avoid process-specific addresses of callables.
    parents = tuple(deps for fn, deps in nodes)
    return trials.digest(ascii((initial, parents, targets, frames)).encode("ascii"))


def timed(build, sample):
    initial, nodes, targets, frames = sample
    start = perf_counter_ns()
    obj = build(initial, nodes, targets)
    outputs = [obj.apply(edits) for edits in frames]
    del obj
    return perf_counter_ns() - start, outputs


def compare(outputs, expected, where):
    trials.need(len(outputs) == len(expected), (where, "answer count"))
    for a, b in zip(outputs, expected):
        trials.need(type(a) is tuple and len(a) == len(b)
                    and all(type(x) is type(y) and x == y for x, y in zip(a, b)),
                    (where, "answer"))


def count(build, sample, expected):
    initial, nodes, targets, frames = sample
    calls = 0

    def wrap(fn):
        def instrumented(*args):
            nonlocal calls
            calls += 1
            return fn(*args)
        return instrumented

    wrapped = tuple((wrap(fn), deps) for fn, deps in nodes)
    obj = build(initial, wrapped, targets)
    replies = []
    for edits in frames:
        replies.append(obj.apply(edits))
    compare(replies, expected, "counted")
    return calls


def prepare(sample, builds):
    expected = trials.module(HERE, "H/audit.py").validate_workload(sample)
    initial, nodes, targets, frames = sample
    info = dict(input_sha256=signature(sample),
                output_sha256=trials.digest(ascii(expected).encode("ascii")),
                inputs=len(initial), nodes=len(nodes), edges=sum(len(p) for f, p in nodes),
                targets=len(targets), frames=len(frames), writes=sum(map(len, frames)))
    info["calls"] = {p: count(make, sample, expected) for p, make in builds.items()}
    trials.need(signature(sample) == info["input_sha256"], "mutated input")
    trials.need(info["calls"]["Full"] == len(nodes) * len(frames), "full count")
    return info, expected


if __name__ == "__main__":
    trials.main(sys.modules[__name__])
