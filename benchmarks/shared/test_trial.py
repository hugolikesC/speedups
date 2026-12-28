"""Small protocol regression tests with fabricated clock values only."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import permutations
from pathlib import Path
import sys
from unittest.mock import patch
from weakref import ref

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenarios as app
import trial
import tables
from trial import METHODS, t, e


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError, TypeError):
        return
    raise AssertionError("missing rejection")


def schedule():
    first, *passes = trial.orders("toy/1")
    t.need(first == list(METHODS) and len(passes) == 8, "warm pass")
    for block in (passes[:4], passes[4:]):
        for column in zip(*block, strict=True):
            t.need(Counter(column) == Counter(METHODS), "positions")
        pairs = Counter(p for row in block for p in zip(row, row[1:]))
        t.need(pairs == Counter(permutations(METHODS, 2)), "adjacent methods")
    log = []

    class Probe:
        def __init__(self, *args):
            log.append("start")

        def value(self):
            log.append("value")
            return 0

        def apply(self, change):
            log.append("edit")
            return 1

        def __del__(self):
            log.append("release")

    ticks = iter((20, 27, 61))

    def tick():
        log.append("clock")
        return next(ticks)

    with patch.object(trial, "build", Probe), patch.object(trial, "perf_counter_ns", tick):
        pair, values = trial.timed("mock", "mock", ((), (b"x",), (("replace", 0, 1, ()),)))
    t.need(pair == [41, 7] and values == [0, 1] and
           log == ["clock", "start", "value", "clock", "edit", "release", "clock"], "clock scope")


def edges():
    first = b"1|100|1|0|1000|2"
    second = b"10|0|1|0|1000|3"
    steps = (app.decode, app.plan, app.cost, app.schedule)
    events = (("move", 0, 1, 1), ("replace", 0, 2, ()), ("replace", 0, 0, (first, first)),
              ("replace", 0, 0, ()), ("move", 1, 1, 0))
    sample = steps, (first, second), events
    info, answers = trial.metadata("dispatch", sample)
    t.need(answers[:3] == [(11, 32, (11, 111)), (11, 32, (11, 101)), (0, 0, (0, 0))], "order")
    t.need(answers[-1] == answers[-2] == answers[-3], "empty edits")
    for capacity in (0, 1, 64):
        with patch.object(trial, "CAPACITY", capacity):
            for method in METHODS:
                counts = trial.work(method, "dispatch", sample, answers)
                if "cache" in counts:
                    t.need(counts["cache"]["entries"] <= capacity, "capacity")
                if capacity == 0 and method == "Shared":
                    t.need(counts["stages"] == [info["visits"]] * 4, "fused common prefix")
                engine = trial.build(method, "dispatch", steps, sample[1])
                held = [engine.value()]
                owner = ref(engine)
                for event in events:
                    held.append(engine.apply(event))
                del engine
                t.need(owner() is None, "engine lifetime")
                trial.compare(held, answers, method)
    reject(trial.compare, [(True,)], [(1,)], "scalar")
    reject(trial.compare, [[1]], [(1,)], "shape")


def artificial():
    cases = {}
    for i, (key, name, sample, info, answers) in enumerate(trial.streams()):
        ticks = iter(range(1, 200))
        with patch.object(trial, "perf_counter_ns", lambda: next(ticks)):
            row = trial.run_order(key, name, sample, answers)
        t.need(all(row["ns"][m] == [[2, 1]] * 8 for m in METHODS), "scored passes")
        row["info"] = info
        row["work"] = {m: trial.work(m, name, sample, answers) for m in METHODS}
        row["memory"] = {m: trial.allocations(m, name, sample, answers) for m in METHODS}
        for j, m in enumerate(METHODS):
            row["ns"][m] = [[100 + (i+j) % 4 + k, 40 + j] for k in range(8)]
        cases[key] = row
    return dict(schema=trial.SCHEMA, capacity=trial.CAPACITY, sources=trial.pins(), cases=cases,
                seeds=list(trial.SEEDS), runtime=dict(os="Mock", machine="Artificial",
                                                     python="3.13.0", hash_seed=t.HASH_SEED))


def records():
    data = artificial()
    trial.verify(e.seal(data), True)
    for error in ("digest", "work", "clock", "order", "source", "output", "count", "memory"):
        record = deepcopy(data)
        case = next(iter(record["cases"].values()))
        if error == "work":
            case["work"]["Shared"]["merges"] += 1
        elif error == "clock":
            case["ns"]["Fused"][0][1] = True
        elif error == "order":
            case["order"][1].reverse()
        elif error == "source":
            record["sources"]["shared.py"] = "0" * 64
        elif error == "output":
            case["info"]["output_sha256"] = "0" * 64
        elif error == "count":
            case["ns"]["LRU"].pop()
        elif error == "memory":
            case["memory"]["Independent"]["peak"] = 0
        sealed = e.seal(record)
        if error == "digest":
            sealed["sha256"] = "0" * 64
        reject(trial.verify, sealed)
    both = {"py313.json": e.seal(data)}
    second = deepcopy(data)
    second["runtime"]["python"] = "3.15.0"
    both["py315.json"] = e.seal(second)
    out = StringIO()
    with patch.object(t, "read", lambda path: both[path.name]), redirect_stdout(out):
        tables.render(tables.records())
    text = out.getvalue()
    t.need(" W " in text and " L " in text and "py315.json" in text, "report comparisons")
    print("Smoke input and work hash", t.fingerprint(
        {k: (c["info"], c["work"]) for k, c in data["cases"].items()}))


if __name__ == "__main__":
    schedule()
    edges()
    tiny = app.generate
    with patch.object(trial, "SEEDS", (1, 2)), patch.object(
            app, "generate", lambda n, seed: tiny(n, seed, tiny=True)):
        records()
    print("Small correctness, allocation, schedule, replay and reporting checks passed.")
