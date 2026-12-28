"""Synthetic controls, independent answer checks and optional real profile playback."""
import argparse
from collections import Counter
from copy import deepcopy
from importlib import import_module
from itertools import count, permutations
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import examples as x
import protocol as p
import tables


class MockPlan:
    def __init__(self, jobs, group, choices, log=()):
        self.jobs, self.group, self.decisions = jobs, group, choices
        self.timings = log
        self.elapsed_ns = 50_000 if log else 0

    def apply(self, job):
        return self.jobs.run(self.name_for(job), job)

    def name_for(self, job):
        return dict(self.decisions).get(self.group(job), "reference")

    def profile(self, revision):
        record = dict(format="speedups.profile.1", revision=revision, grouped=True, choices=self.decisions)
        return json.dumps(record, separators=(",", ":")).encode("ascii")


class MockJobs:
    def __init__(self, task):
        self.task, self.methods = task, task.methods

    def reference(self, job):
        return x.oracle(self.task, job)

    def __call__(self, job):
        return self.task.hand(job)

    def run(self, name, job):
        assert name in self.methods
        return self(job)

    def tune(self, samples, *, group, min_gain, max_loss):
        assert (min_gain, max_loss) == (10, 20)
        log, choices = [], {}
        for i, job in enumerate(samples):
            label = group(job)
            winner = self.methods[-1] if label else "reference"
            choices[label] = winner
            for name in self.methods:
                n = 6 if len(self.methods) == 3 else 4
                ns = tuple((60 if name == winner else 100) + j for j in range(n))
                log.append((i, label, name, ns))
        return MockPlan(self, group, tuple(choices.items()), log)

    def restore(self, raw, *, revision, group):
        info = json.loads(raw)
        assert revision == info["revision"]
        return MockPlan(self, group, info["choices"])


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("accepted damaged record")


def synthetic(pin):
    with patch.object(x.Task, "bind", lambda task, engine: MockJobs(task)):
        record = d.execute(object, False, pin, clock=count(0, 1_000_000).__next__)
        record["runtime"] = dict(python="3.13.0", os="Linux", machine="x86_64", seed=d.HASH)
        d.execute(object, False, pin, replay=record)
    for task in x.TASKS:
        entry = record["portable"]["rows"][task.name]
        for i, job in enumerate(entry["held"]):
            warm, *rows = job["order"]
            n = len(warm)
            assert Counter(warm) == Counter(("hand", *task.methods, "learned"))
            assert len(rows) == n*(2 if n % 2 else 1)
            for column in zip(*rows):
                assert set(column) == set(warm) and set(Counter(column).values()) == {len(rows)//n}
            pairs = Counter(pair for row in rows for pair in zip(row, row[1:]))
            assert set(pairs) == set(permutations(warm, 2)) and set(pairs.values()) == {len(rows)//n}
            job["ns"] = [[(j or 999)*(1+warm.index(m)) for m in row]
                         for j, row in enumerate(job["order"])]
            assert tables.medians(job) == {m: (len(rows)+1)*(1+k) for k, m in enumerate(warm)}
            assert job["order"] == p.schedule(task, i)
    other = deepcopy(record)
    other["runtime"]["python"] = "3.15.0"
    text = "\n".join(tables.report([record, other], pin))
    assert "dashboard" in text and "never" in text
    for mistake in ("profile", "time", "route", "label", "order"):
        bad = deepcopy(record)
        entry = bad["portable"]["rows"]["shipping"]
        if mistake == "profile":
            entry["receipt"]["profile"] += " "
        if mistake == "time":
            entry["held"][0]["ns"][0][0] = True
        if mistake == "route":
            entry["held"][0]["route"] = "disabled"
        if mistake == "label":
            entry["receipt"]["log"][0][1] = 1
        if mistake == "order":
            entry["held"][2]["order"][1].reverse()
        reject(d.validate, bad, pin)
    return record, other


def package_test(pin, example, source, native):
    # Import the locked tuner under a synthetic clock. Require the expected
    # binding before training, so this check never needs live measurements.
    clock = count(0, 71).__next__
    with patch("time.perf_counter_ns", clock), d.runtime(d.sources(source)) as factory:
        tuner = import_module("speedups._tune").Tuned
        assert tuner.__init__.__kwdefaults__["clock"] is clock
        example["native"] = example["portable"]
        d.execute(factory, native, pin, replay=example)
        result = d.execute(factory, native, pin, clock=count(0, 1_000_000).__next__)
        result["runtime"] = example["runtime"]
        d.validate(result, pin)
        for backend in ("portable", "native"):
            if result[backend]:
                for row in result[backend]["rows"].values():
                    assert all(name == "reference" for _, name in row["receipt"]["decisions"])
        d.execute(factory, native, pin, replay=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", action="store_true", help="play mock choices on the pinned package")
    parser.add_argument("--native", action="store_true", help="also play on the native program backend")
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    p.need(__debug__ and sys.dont_write_bytecode, "use -B without -O")
    assert tables.payback(20, 10, 5) == 1 and tables.payback(20, 10, 6) == 2
    assert tables.payback(20, 20, 2) == "never"
    names = ("reference", "configured", "table")
    assert p.choose(names, [dict(zip(names, (100, 90, 90)))]) == "configured"
    assert p.choose(names, [dict(zip(names, (100, 10, 91))),
                            dict(zip(names, (100, 121, 91)))]) == "reference"
    pin = {"tasks": {task.name: p.describe(task) for task in x.TASKS}}
    data, _ = synthetic(pin)
    if args.package or args.native or args.source:
        package_test(pin, data, args.source, args.native)
    print("Checked independent answers, schedules, guard decisions, playback and mock evidence.")


if __name__ == "__main__":
    main()
