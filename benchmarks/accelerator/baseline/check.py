"""Exercise both orders, profile decisions and loss reporting with artificial clocks."""
import argparse
from copy import deepcopy
from importlib import import_module
from itertools import count, permutations
import json
from pathlib import Path
import sys
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables


def fake_pair(task, meta, pair):
    order = d.ORDERS[pair]
    fits, choices = {}, {}
    for arm in order:
        log, labels = [], {}
        for i, job in enumerate(meta["jobs"][:len(d.TRAIN)]):
            label = job["group"]
            selected = task.methods[-1] if label == (arm == "original") else "reference"
            labels[label] = selected
            for name in task.methods:
                log.append([i, label, name, [50 if name == selected else 100] *
                            (6 if len(task.methods) == 3 else 4)])
        choices[arm] = labels
        profile = dict(format="speedups.profile.1", revision=d.revision(task, pair, arm),
                       grouped=True, choices=list(labels.items()))
        info = dict(elapsed=10000, profile=json.dumps(profile, separators=(",", ":")),
                    decisions=[list(v) for v in labels.items()], log=log)
        fits[arm] = dict(bind=3000, generate=6000, tune=12000, receipt=info)
    held = []
    for i, job in enumerate(meta["jobs"][len(d.TRAIN):]):
        rows = d.schedule(task, pair, i)
        assert sorted(map(tuple, rows[1:])) == sorted(permutations(d.ARMS))
        routes = {arm: choices[arm][job["group"]] for arm in order}
        costs = dict(hand=20, original=25, baseline=10 if pair else 40)
        ns = [[(costs[m]+(j if j else 1000))*10000 for m in row] for j, row in enumerate(rows)]
        obs = dict(order=rows, routes=routes, ns=ns)
        assert tables.medians(obs) == {m: (2*v+7)*10000 for m, v in costs.items()}
        held.append(obs)
    return dict(order=list(order), fits=fits, held=held)


def synthetic(pin):
    y = d.runner
    rows = {t.name: [fake_pair(t, pin["tasks"][t.name], i) for i in range(2)] for t in d.x.TASKS}
    data = dict(freeze=y.mark(pin), portable=dict(rows=rows), native=None,
                runtime=dict(python="3.13.0", os="Linux", machine="x86_64", seed=y.HASH))
    other = deepcopy(data)
    other["runtime"]["python"] = "3.15.0"
    lines = list(tables.report([data, other], pin))
    for tag, expected in (("OB", "| H O |"), ("BO", "| — |")):
        selected = [line for line in lines if line.startswith(f"| 3.13.0 | {tag} | restock |")]
        assert len(selected) == 7 and selected[0].endswith(expected)
        assert all(row.endswith(expected) for row in selected[-4:])
        assert [r.split("|")[4].strip() for r in selected[1:3]] == list(tag)
    for damage in ("order", "pairs", "receipt", "route", "clock"):
        corrupted = deepcopy(data)
        app = corrupted["portable"]["rows"]["dashboard"]
        if damage == "order":
            app[0]["order"].reverse()
        if damage == "pairs":
            app.reverse()
        if damage == "receipt":
            app[0]["fits"] = app[1]["fits"]
        if damage == "route":
            app[0]["held"][2]["routes"]["original"] = "wrong"
        if damage == "clock":
            app[1]["held"][1]["ns"][2][0] = True
        try:
            y.validate(corrupted, pin)
        except ValueError:
            continue
        raise AssertionError("accepted " + damage)
    return data


def package(pin, source, native, data):
    y = d.runner
    tick = count(0, 71).__next__
    with patch("time.perf_counter_ns", tick), y.runtime(y.sources(source)) as factory:
        assert import_module("speedups._tune").Tuned.__init__.__kwdefaults__["clock"] is tick
        data["native"] = data["portable"]
        y.execute(factory, native, pin, replay=data)
        observed = y.execute(factory, native, pin, clock=count(0, 1_000_000).__next__)
        observed["runtime"] = data["runtime"]
        y.validate(observed, pin)
        for section in (observed["portable"], observed["native"]):
            if section:
                for pairs in section["rows"].values():
                    for pair in pairs:
                        assert all(set(o["routes"].values()) == {"reference"} for o in pair["held"])
        y.execute(factory, native, pin, replay=observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", action="store_true")
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    d.need(__debug__ and sys.dont_write_bytecode, "use -B without -O")
    assert tables.interval(20, 10, 10) == "all" and tables.interval(20, 10, 11) == "≥2"
    assert tables.interval(20, 20, 1) == "never" and tables.interval(10, 20, -29) == "1–2"
    assert tables.interval(10, 20, -9) == "never" and tables.interval(20, 20, 0) == "all"
    assert not {s for s, _ in d.TRAIN+d.HELD}.intersection(d.x.TRAIN+d.x.HELD)
    for task in d.x.TASKS:
        for arm in d.ORDERS[0]:
            engine = Mock()
            for fn in ("map", "watch", "then", "top", "emit"):
                getattr(engine, fn).return_value = engine
            d.bind(task, engine, arm)
            extra = {"baseline": task.hand} if arm == "baseline" else {}
            engine.streams.assert_called_once_with(integers=task.integers, size=task.size, **extra)
    pin = dict(tasks={t.name: d.describe(t) for t in d.x.TASKS})
    data = synthetic(pin)
    if args.package or args.native or args.source:
        package(pin, args.source, args.native, data)
    print("Verified both fit orders, balanced dispatch, outcomes and synthetic receipts.")


if __name__ == "__main__":
    main()
