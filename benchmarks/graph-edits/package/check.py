"""Replay the generated graph streams through both public interfaces, offline."""
from operator import add, mul
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDY.parent.parent), str(STUDY.parent)]
from speedups import EditGraph, Graph
import sequence_trials as t

study = t.module(STUDY, "compare.py")
oracle = t.module(STUDY, "H/audit.py")


class Bound:
    """Reconstruct the exact declarations, keeping one handle per input."""

    def __init__(self, initial, nodes, targets):
        graph = Graph()
        self.inputs = tuple(graph.input(v) for v in initial)
        slots = list(self.inputs)
        for fn, parents in nodes:
            slots.append(graph.call(fn, *(slots[i] for i in parents)))
        outputs = tuple(slots[i] for i in targets)
        start, operations, selected = graph.plan(*outputs)
        study.compare([start], [initial], "input slots")
        t.need(selected == targets and len(operations) == len(nodes)
               and all(f is g and p == q for (f, p), (g, q) in zip(operations, nodes)),
               "reconstructed topology or callback")
        self.runner = graph.compile(*outputs)

    def apply(self, edits):
        return self.runner.apply({self.inputs[k]: v for k, v in edits.items()})


INTERFACES = {"Graph": Bound, "EditGraph": EditGraph}


def replay(make, sample, expected, where):
    initial, nodes, targets, frames = sample
    runner = make(initial, nodes, targets)
    outputs = [runner.apply(frame) for frame in frames]
    del runner
    study.compare(outputs, expected, where)


class Bands:
    __hash__ = None

    def __call__(self, grams):
        return (grams + 99) // 100


def parcel():
    # The raw weight remains a target even when the price band stays the same.
    initial = (101, 40, 5)
    nodes = ((Bands(), (0,)), (mul, (3, 1)), (add, (4, 2)))
    targets = (5, 3, 0, 5)
    frames = [{}, {0: 199}, {0: 201}, {1: 30, 2: 7}, {0: 201}, {}]
    sample = initial, nodes, targets, frames
    expected = oracle.validate(sample)
    study.compare(expected[:4], [(85, 2, 101, 85), (85, 2, 199, 85),
                                 (125, 3, 201, 125), (97, 3, 201, 97)], "parcel")
    for name, make in INTERFACES.items():
        replay(make, sample, expected, name)
        # Separately observe the branch downstream of the unhashable operation.
        calls = []

        def charge(bands, rate):
            calls.append((bands, rate))
            return bands * rate

        traced = (nodes[0], (charge, (3, 1)), nodes[2])
        runner = make(initial, traced, targets)
        replies = [runner.apply({})]
        calls.clear()
        replies.append(runner.apply(frames[1]))
        unchanged = len(calls)
        calls.clear()
        replies.append(runner.apply(frames[2]))
        study.compare(replies, expected[:3], (name, "observed parcel"))
        print(name, "charge calls for unchanged and changed bands", unchanged, len(calls))


def check(stage, files):
    records = [t.read(STUDY / file) for file in files]
    for data in records:
        t.check_header(study, data, stage)
    totals = dict.fromkeys(INTERFACES, 0)
    keys = set()
    frames = differences = 0
    for key, sample in t.streams(study, stage):
        t.need(key not in keys, "duplicate stream")
        keys.add(key)
        expected = oracle.validate_workload(sample)
        frames += len(expected)
        signature = study.signature(sample)
        output = t.digest(ascii(expected).encode("ascii"))
        observed = {}
        for name, make in INTERFACES.items():
            replay(make, sample, expected, (key, name))
            observed[name] = study.count(make, sample, expected)
            totals[name] += observed[name]
            t.need(study.signature(sample) == signature, (key, name, "mutated inputs"))
        for file, data in zip(files, records, strict=True):
            info = data["cases"][key]["info"]
            t.need(signature == info["input_sha256"] and output == info["output_sha256"],
                   (file, key, "recorded inputs or oracle"))
            for name, count in observed.items():
                if count != info["calls"]["F"]:
                    print("Callback count changed", file, key, name, info["calls"]["F"], count)
                    differences += 1
    t.need(all(keys == set(data["cases"]) for data in records), "incomplete replay")
    print(stage, len(keys), "streams,", frames, "replies per interface, calls", totals,
          "recorded count differences", differences)


if __name__ == "__main__":
    parcel()
    check("development", ("development.json",))
    check("test", ("test-313.json", "test-315.json"))
