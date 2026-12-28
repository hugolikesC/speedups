"""Small independent correctness, work, schedule and synthetic-clock checks."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import permutations
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch
from weakref import ref

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
import tables


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError, TypeError):
        return
    raise AssertionError("missing rejection")


def branches():
    def branch(r):
        if r[0] == 0:
            return r[1], r[-1], r[1]
        if r[0] == 1:
            return r[3 + r[2]], r[2]
        if r[0] == 2:
            return None
        return tuple(r[i] for i in range(1, 9))

    rng = Random(8147)
    rows = [(rng.randrange(4), rng.choice((-1, -2)), rng.randrange(5),
             *(rng.randrange(3) for _ in range(6))) for _ in range(1000)]
    for fn in (branch, lambda r: r[1], lambda r: (), lambda r: None,
               lambda r: tuple(r[i] for i in range(8))):
        expected = [fn(r) for r in rows]
        for stats in (None, Counter()):
            cached = t.cl.Reuse(fn, stats)
            for r, want in zip(rows, expected, strict=True):
                t.need(t.equal(cached(r), want), "conditional read mismatch")
                t.need(len(cached.paths) <= 2 and 0 <= cached.size <= 64, "cache limits")

    # A warm hit at call 33 must be skipped after a cold run of 32 misses.
    stats = Counter()
    memo = t.cl.Reuse(lambda r: r[0], stats)
    for i in range(32):
        t.need(memo((i,)) == i, "cold")
    for _ in range(97):
        t.need(memo((0,)) == 0, "pause")
    t.need(stats["bypass"] == 96 and stats["stores"] == 32 and stats["probes"] == 32,
           "miss pause boundary")
    # Repetition delays the pause. Overfill one table to test whole-entry eviction.
    stats = Counter()
    memo = t.cl.Reuse(lambda r: r[0], stats)
    for i in range(130):
        t.need(memo((i,)) == memo((i,)) == i, "growth")
    t.need(stats["stores"] == 130 and stats["evicted"] == 66 and not stats["bypass"], "eviction")
    reject(t.compare, [(4, True)], [(4, 1)], "typed")
    reject(t.compare, [(4, [2])], [(4, (2,))], "shape")
    reject(t.compare, [(2, 1), (1, 1)], [(1, 1), (2, 1)], "order")


def lru_calls(keys):
    items = []
    misses = 0
    for k in keys:
        if k in items:
            items.remove(k)
        else:
            misses += 1
        items.insert(0, k)
        del items[64:]
    return misses


def schedule(order):
    t.need(order[0] == list(t.METHODS) and len(order) == 9, "excluded warmup")
    for block in (order[1:5], order[5:9]):
        for column in zip(*block, strict=True):
            t.need(Counter(column) == Counter(t.METHODS), "positions")
        pairs = Counter(pair for row in block for pair in zip(row, row[1:]))
        t.need(pairs == Counter(permutations(t.METHODS, 2)), "adjacency")


def clock():
    log = []

    class Probe:
        def __init__(self):
            log.append("build")

        def __call__(self, row):
            log.append("call")
            return row

        def __del__(self):
            log.append("del")

    def fake_time():
        log.append("clock")
        return len(log)

    with patch.object(t, "build", lambda *args: (Probe(), None)), patch.object(
            t, "perf_counter_ns", fake_time):
        times, got = t.timed("", "", (), ((4, (1,)), (9, (2,))))
    t.need(log == ["clock", "build", "clock", "call", "call", "del", "clock"]
           and times == [6, 2] and got == [(4, (1,)), (9, (2,))], "timestamp scope")


def synthetic():
    cases = {}
    for i, (label, name, cat, events, expected, info) in enumerate(t.streams()):
        selector = t.apps.BIND[name](cat, lambda _: lambda *args: args)
        hand = lru_calls(selector(r) for _, r in events)
        whole = lru_calls(r for _, r in events)
        ticks = iter(range(120))
        with patch.object(t, "perf_counter_ns", lambda: next(ticks)):
            row = t.rounds(label, name, cat, events, expected)
        schedule(row["order"])
        t.need(all(values == [[2, 1]]*8 for values in row["ns"].values()), "timings")
        row["info"] = info
        row["work"] = {m: t.work(m, name, cat, events, expected) for m in t.METHODS}
        row["memory"] = {m: t.memory(m, name, cat, events, expected) for m in t.METHODS}
        work = row["work"]
        t.need(whole == work["Payload"]["calls"] and hand == work["Hand"]["calls"], "list LRU")
        learned = work["CL"]
        if name in ("rolling", "reroute", "stencil"):
            t.need(learned["calls"] == len(events) and learned["bypass"] == 96, label)
        if name == "stencil":
            t.need(learned["wide"] == 48 and not learned["entries"], label)
        if name == "reroute":
            t.need(learned["drops"] == 46 and learned["builds"] == 48, label)
        if name in ("sensor", "routing", "calendar"):
            t.need(learned["builds"] == 2 and learned["calls"] <= 48, label)
        for j, m in enumerate(t.METHODS):
            step, cache = t.build(m, name, cat)
            owners = [ref(obj) for obj in (step, cache) if obj is not None]
            answer = t.execute(step, events)
            del step, cache
            t.need(all(owner() is None for owner in owners), "lifetime")
            t.compare(answer, expected, label)
            row["ns"][m] = [[150 + (i+j) % 4 + k, 20 + j] for k in range(8)]
        cases[label] = row
    return dict(plan=t.header(), cases=cases,
                runtime=dict(python="3.13.0", os="Fake", machine="Test", hash_seed=t.HASH_SEED))


def recording():
    data = synthetic()
    t.verify(t.seal(data), True)
    for error in ("checksum", "source", "output", "order", "work", "timing", "memory"):
        bad = deepcopy(data)
        first = next(iter(bad["cases"].values()))
        if error == "source":
            bad["plan"]["sources"][t.SUBJECT] = "0"*64
        elif error == "output":
            first["info"]["output_sha256"] = "0"*64
        elif error == "order":
            first["order"][3].reverse()
        elif error == "work":
            first["work"]["CL"]["fields"] += 1
        elif error == "timing":
            first["ns"]["Direct"][2][0] = True
        elif error == "memory":
            first["memory"]["Hand"]["peak"] = 0
        sealed = t.seal(bad)
        if error == "checksum":
            sealed["sha256"] = "0"*64
        reject(t.verify, sealed)
    other = deepcopy(data)
    other["runtime"]["python"] = "3.15.0"
    sources = {"py313.json": t.seal(data), "py315.json": t.seal(other)}
    report = StringIO()
    with patch.object(t, "read", lambda path: sources[path.name]), redirect_stdout(report):
        tables.render(tables.records())
    text = report.getvalue()
    t.need(" W " in text and " L " in text and "vs Hand" in text and "py315.json" in text,
           "paired report")
    print("Small input, output and work digest", t.fingerprint(
        {k: (c["info"], c["work"]) for k, c in data["cases"].items()}))


if __name__ == "__main__":
    branches()
    clock()
    generate = t.apps.generate
    with patch.object(t, "SEEDS", (1, 2)), patch.object(
            t.apps, "generate", lambda n, seed: generate(n, seed, small=True)):
        recording()
    print("All small checks passed with synthetic clock values.")
