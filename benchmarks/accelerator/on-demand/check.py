"""Use synthetic clocks to test coverage, loss reporting and training replay."""
import argparse
from copy import deepcopy
from importlib import import_module
from itertools import count, permutations
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables
from driver import need, runner


def receipt(task, meta, index, order, repeat):
    methods = task.methods
    choices, log = {}, []
    for i, facts in enumerate(meta["jobs"][:len(d.TRAIN)]):
        label = facts["group"]
        winner = methods[(repeat + int(label)) % len(methods)]
        choices[label] = winner
        for method in methods:
            # Distinct samples, methods and rounds reveal an incorrect clock order.
            cost = 50 if method == winner else 110
            times = [cost + 2*i + offset + methods.index(method)
                     for offset in range(6 if len(methods) == 3 else 4)]
            log.append([i, label, method, times])
    decisions = [list(pair) for pair in choices.items()]
    profile = dict(format="speedups.profile.1", revision=d.revision(task, index, order),
                   grouped=True, choices=decisions)
    return dict(profile=json.dumps(profile, separators=(",", ":")), elapsed=20000,
                log=log, decisions=decisions)


def application(task, meta, backend):
    held = []
    for i, facts in enumerate(meta["jobs"][len(d.TRAIN):]):
        orders = meta["orders"][i]
        need(sorted(map(tuple, orders)) == sorted(permutations(d.ARMS)), "balance")
        trials = []
        for r, order in enumerate(orders):
            info = receipt(task, meta, i, order, r)
            choice = dict(info["decisions"]).get(facts["group"], "reference")
            phases = {
                "H": dict(run=1000+r),
                "F": dict(bind=10, run=(800, 1200, 990, 900)[i]+r),
                "T": dict(bind=11, generate=1200, tune=23000, run=700+r),
            }
            for row in phases.values():
                row.update(total=sum(row.values()), input=facts["input"], answer=facts["answer"])
            phases["T"].update(receipt=info, choice=choice,
                               samples=[j["input"] for j in meta["jobs"][:len(d.TRAIN)]])
            trials.append(dict(order=order, **phases))
        held.append(dict(first=facts[backend], trials=trials))
    return dict(backend=backend, held=held)


def artificial(pin, native=True):
    sample = dict(freeze=runner.mark(pin), native=None,
                  runtime=dict(python="3.13.0", os="Linux", machine="test", seed=runner.HASH))
    for section in (("portable", "native") if native else ("portable",)):
        rows = {t.name: application(t, pin["tasks"][t.name], section)
                for t in runner.tasks(section == "native")}
        sample[section] = dict(rows=rows)
        if section == "native":
            sample[section].update(build=50000, load=2000, size=43, binary="a"*64)
    return sample


def check(pin):
    record = artificial(pin)
    other = deepcopy(record)
    other["runtime"]["python"] = "3.15.0"
    lines = list(tables.report([record, other], pin))
    need(sum(row.startswith("| All | 20 |") and "10/5/5" in row for row in lines) == 2,
         "missing portable ties or losses")
    need(sum(row.startswith("| All | 12 |") and "6/3/3" in row for row in lines) == 2,
         "missing native ties or losses")
    app = record["portable"]["rows"]["labels"]
    medians = tables.medians(app["held"][0])
    need((medians["H"], medians["F"], medians["T", "setup"]) == (2005, 1625, 48422),
         "half-nanosecond median")
    for damage in ("input", "answer", "sample", "fit", "group", "profile", "T route", "F route",
                   "clock", "bind", "order", "coverage", "backend", "charge", "duration"):
        corrupted = deepcopy(record)
        job = corrupted["portable"]["rows"]["labels"]["held"][0]
        row = job["trials"][0]
        if damage == "input":
            row["T"]["input"] = "bad"
        if damage == "answer":
            row["F"]["answer"] = "bad"
        if damage == "sample":
            row["T"]["samples"].reverse()
        if damage == "fit":
            row["T"]["receipt"]["log"][0][3][0] = 100000
        if damage == "group":
            row["T"]["receipt"]["log"][0][1] = 1
        if damage == "profile":
            row["T"]["receipt"]["profile"] += " "
        if damage == "T route":
            row["T"]["choice"] = "wrong"
        if damage == "F route":
            job["first"] = "wrong"
        if damage == "clock":
            row["T"]["total"] += 1
        if damage == "bind":
            row["F"]["bind"] = True
        if damage == "order":
            job["trials"].reverse()
        if damage == "coverage":
            del corrupted["native"]["rows"]["dashboard"]
        if damage == "backend":
            corrupted["portable"]["rows"]["events"]["backend"] = "native"
        if damage == "charge":
            corrupted["native"]["load"] = False
        if damage == "duration":
            row["H"]["run"] = row["H"]["total"] = 0
        try:
            runner.validate(corrupted, pin)
        except ValueError:
            continue
        raise AssertionError("accepted " + damage)
    return record


def package(pin, source, native, data):
    tick = count(0, 71).__next__
    with patch("time.perf_counter_ns", tick), runner.runtime(runner.sources(source)) as factory:
        need(import_module("speedups._tune").Tuned.__init__.__kwdefaults__["clock"] is tick,
             "tuner not using artificial clock")
        # Exercise every actual calibration path with deterministic durations.
        result = runner.execute(factory, native, pin, clock=count(0, 1000000).__next__)
        result["runtime"] = data["runtime"]
        runner.validate(result, pin)
        # Verify all methods, not just the reference selected by a constant clock.
        runner.execute(factory, native, pin, replay=data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--package", action="store_true")
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    pin = runner.locked()
    record = check(pin)
    print("Checked all orders, setup charges, loss counts and 15 damaged recordings", flush=True)
    if args.package or args.native:
        package(pin, args.source, args.native, record)
        print("Verified the pinned package and all choices with artificial clocks")


if __name__ == "__main__":
    main()
