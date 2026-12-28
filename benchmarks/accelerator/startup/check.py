"""Exercise the schedule, decisions, reports and rejection logic with artificial costs."""
from copy import deepcopy
from itertools import permutations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import protocol as p
import tables
from protocol import need


def rejects(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("accepted an invalid record")


def scheduling(schedules):
    need(len(schedules) == 208, "block count")
    for mode in p.MODES:
        for name in p.CASES:
            for seed in p.HELD:
                blocks = [r for r in schedules if (r["mode"], r["case"], r["seed"]) == (mode, name, seed)]
                need([r["row"] for r in blocks] == list(range(4)), "row coverage")
                orders = [r["order"] for r in blocks]
                need(all(sorted(col) == sorted(p.ARMS) for col in orders + list(zip(*orders))),
                     "unbalanced positions")
                edges = [pair for order in orders for pair in zip(order, order[1:])]
                need(sorted(edges) == sorted(permutations(p.ARMS, 2)), "unbalanced neighbors")


def receipt(jobs, candidate):
    log = [[i, None, name, [100 if name == "reference" else candidate]*4]
           for i in range(2) for name in p.METHODS]
    return dict(samples=[jobs[str(seed)]["items"] for seed in p.TRAIN],
                log=log, choice="reference" if candidate > 90 else "configured", elapsed=3000)


def artificial(pin, python):
    """Fabricated values for testing only. This function never measures or writes results."""
    blocks = []
    for spec in pin["schedule"]:
        jobs = pin["cases"][spec["case"]]["jobs"]
        held = jobs[str(spec["seed"])]
        batch = []
        for arm in spec["order"]:
            kind = spec["row"]
            run = {"D": 100, "C": 103, "M": (80, 85, 100, 102)[kind], "T": 80}[arm]
            setup = 4000 if arm == "T" else 0
            imports = 50 if arm in "MT" else 0
            batch.append(dict(arm=arm, items=held["items"], reply=held["reply"], imports=imports,
                              read=20, setup=setup, run=run, process=20000+imports+run+setup,
                              training=receipt(jobs, 90+kind) if arm == "T" else None))
        blocks.append(dict(spec=dict(spec), observations=batch))
    return dict(runtime=dict(machine="test", os="Linux", python=python, seed=p.HASHSEED),
                lock=d.mark(pin), blocks=blocks)


def main():
    pin = d.locked()
    scheduling(pin["schedule"])
    need(p.answer("labels-repeat-16", ("  CAFÉ  Shade", "Ｓｐａｒｅ  Part ", "KIT   Box")) ==
         ("café shade", "spare part", "kit box"), "label oracle")
    need(p.answer("cheap-repeat-16", (0, 3, -7)) == (1, 4, -6), "integer oracle")
    for name, (_, mix, n) in p.CASES.items():
        used = set()
        for seed in p.HELD + p.TRAIN:
            data = p.inputs(name, seed)
            need(len(data) == n and len(set(data)) == p.vocabulary(mix, n), "frequency")
            need(used.isdisjoint(data), "training and held overlap")
            used.update(data)
    records = [artificial(pin, v) for v in ("3.13.0", "3.15.0")]
    rendered = "\n".join(tables.report(records, pin))
    need(rendered.count("### First call after import") == 4 and "4/2/2" in rendered,
         "missing mixes, losses or ties")
    record = records[0]
    group = tables.by_case(record, "source")["labels-repeat-16"]
    med, gap, wins, ties = tables.stats(group, "call")
    need(med == dict(D=200, C=206, M=185, T=8160) and (gap, wins, ties) == (6, 4, 2),
         "unrounded half-unit medians")
    need(tables.stats(group, "process")[2:] == (0, 0), "imports omitted")
    rejects(lambda: list(tables.report(records[::-1], pin)))
    other = deepcopy(records[1])
    other["runtime"]["machine"] = "elsewhere"
    rejects(lambda: list(tables.report([record, other], pin)))
    for path, value in (
        (("lock",), "bad"),
        (("runtime", "seed"), "0"),
        (("blocks", 0, "spec", "row"), False),
        (("blocks", 0, "spec", "order"), "DDDD"),
        (("blocks", -1, "observations"), []),
    ):
        bad = deepcopy(record)
        parent = bad
        for step in path[:-1]:
            parent = parent[step]
        parent[path[-1]] = value
        rejects(p.validate, bad, pin)
    spec = record["blocks"][0]["spec"]
    arms = {o["arm"]: o for o in record["blocks"][0]["observations"]}
    for arm, field, value in (
        ("D", "items", "bad"), ("D", "setup", False), ("D", "reply", "bad"),
        ("D", "training", {}), ("C", "read", True), ("C", "arm", "D"),
        ("M", "run", 0), ("M", "imports", 0), ("M", "process", 120),
        ("T", "setup", 100), ("T", "read", -1),
    ):
        rejects(p.observation, pin, spec, arm, dict(arms[arm], **{field: value}))
    sample = arms["T"]["training"]
    for field, value in (
        ("samples", sample["samples"][::-1]), ("choice", "reference"),
        ("log", sample["log"][::-1]), ("elapsed", 1), ("elapsed", 4001),
    ):
        rejects(p.observation, pin, spec, "T", dict(arms["T"], training=dict(sample, **{field: value})))
    log = deepcopy(sample["log"])
    log[1][3] = [121]*4
    log[3][3] = [40]*4
    need(p.chosen(log) == "reference", "per-sample safeguard")
    print("Checked all balanced blocks, disjoint inputs, exact clocks, tables and corruptions")


if __name__ == "__main__":
    main()
