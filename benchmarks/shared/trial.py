"""Account for producer updates and all three consumer replies in one process."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import gc
from hashlib import sha256
from operator import add, itemgetter
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns
import tracemalloc

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import scenarios as app
from shared import Store
import edit_trials as e
from edit_trials import t

METHODS = ("Independent", "Fused", "LRU", "Shared")
SEEDS = (221459, 771953)
CAPACITY = 16384
SCHEMA = "ordered-pieces-v1"
SHARED_SHA = "3cf4215a98dd334bd7f5435d8e26859067fd2df62593f45b98c4b6cc7c149133"


def pins():
    files = ("../sequence_trials.py", "../edit_trials.py", "PLAN.md", "trial.py", "scenarios.py",
             "shared.py", "check.py", "tables.py", "test_trial.py")
    values = e.pins(HERE, files)
    t.need(values["shared.py"] == SHARED_SHA, "shared engine changed")
    return values


def orders(key):
    rng = Random(int(t.digest(key.encode("ascii"))[:16], 16))
    rows = [list(METHODS)]
    for _ in range(2):
        block = [[METHODS[(i + d) % 4] for d in (0, 1, 3, 2)] for i in range(4)]
        rng.shuffle(block)
        pairs = Counter(p for row in block for p in zip(row, row[1:]))
        t.need(len(pairs) == 12 and set(pairs.values()) == {1}, "neighbors")
        t.need(all(Counter(col) == Counter(METHODS) for col in zip(*block)), "positions")
        rows.extend(block)
    return rows


def pipeline(stages, rows):
    for stage in stages:
        rows = map(stage, rows)
    return rows


def independent(stages, rows, ordered):
    x = sum(map(itemgetter(0), pipeline(stages, rows)))
    y = sum(map(itemgetter(1), pipeline(stages, rows)))
    third = map(itemgetter(2), pipeline(stages, rows))
    if ordered:
        elapsed = finish = 0
        for duration, ready in third:
            elapsed += duration
            finish = max(finish + duration, ready)
        return x, y, (elapsed, finish)
    return x, y, max(third, default=0)


def fused(rows, ordered):
    x = y = 0
    if ordered:
        elapsed = finish = 0
        for qty, energy, (duration, ready) in rows:
            x += qty
            y += energy
            elapsed += duration
            finish = max(finish + duration, ready)
        return x, y, (elapsed, finish)
    peak = 0
    for a, b, c in rows:
        x += a
        y += b
        if c > peak:
            peak = c
    return x, y, peak


def compose(stages):
    if len(stages) == 1:
        return stages[0]
    decode, plan, cost, schedule = stages
    return lambda data: schedule(cost(plan(decode(data))))


class Flat:
    """All three list controls update the producer exactly once per edit."""

    def __init__(self, label, ordered, stages, initial):
        self.rows = list(initial)
        self.ordered = ordered
        self.independent = label == "Independent"
        if label == "LRU":
            self.cached = lru_cache(maxsize=CAPACITY)(compose(stages))
            stages = (self.cached,)
        self.stages = stages

    def value(self):
        if self.independent:
            return independent(self.stages, self.rows, self.ordered)
        return fused(pipeline(self.stages, self.rows), self.ordered)

    def apply(self, event):
        op, i, j, value = event
        if op == "replace":
            self.rows[i:j] = value
        else:
            moved = self.rows[i:j]
            del self.rows[i:j]
            self.rows[value:value] = moved
        return self.value()


def counted_merge(fn, counts):
    def combine(a, b):
        counts["merges"] += 1
        return fn(a, b)
    return combine


class Shared:
    def __init__(self, name, ordered, stages, initial, counts):
        s = self.store = Store(max_entries=CAPACITY)
        prefix = None
        for i, fn in enumerate(stages):
            prefix = s.map(f"{name}/stage-{i}@1", fn, prefix)
        self.queries = []
        for i, (merge, empty) in enumerate(((add, 0), (add, 0),
                                             (app.compose, (0, 0)) if ordered else (max, 0))):
            column = s.map(f"{name}/field-{i}@1", itemgetter(i), prefix)
            if counts is not None:
                merge = counted_merge(merge, counts)
            self.queries.append(s.reduce(f"{name}/answer-{i}@1", column, merge, empty))
        self.doc = s.document(initial)

    def value(self):
        return self.doc.results(*self.queries)

    def apply(self, event):
        op, i, j, value = event
        if op == "replace":
            self.doc.replace(i, j, value)
        else:
            self.doc.move(i, j, value)
        return self.value()


def build(method, name, stages, initial, counts=None):
    ordered = name == "dispatch"
    if method == "Shared":
        return Shared(name, ordered, stages, initial, counts)
    return Flat(method, ordered, stages, initial)


def copy_pieces(items):
    # Each method pays for hashing any supplied piece whose content it indexes.
    return tuple(memoryview(data).tobytes() for data in items)


def copy_event(event):
    op, i, j, arg = event
    return (op, i, j, copy_pieces(arg)) if op == "replace" else event


def timed(method, name, sample):
    stages, initial, edits = sample
    supplied = copy_pieces(initial)
    updates = tuple(map(copy_event, edits))
    gc.collect(0)
    start = perf_counter_ns()
    engine = build(method, name, stages, supplied)
    outputs = [engine.value()]
    first = perf_counter_ns()
    for event in updates:
        outputs.append(engine.apply(event))
    del engine
    stop = perf_counter_ns()
    return [stop - start, first - start], outputs


def metadata(name, sample):
    stages, initial, edits = sample
    digest = sha256()

    def put(n):
        digest.update(n.to_bytes(8, "big"))

    def supply(items):
        put(len(items))
        for data in items:
            put(len(data))
            digest.update(data)

    supply(initial)
    rows = list(initial)
    answers = [app.reference(name, rows)]
    visits = len(rows)
    payload = received = sum(map(len, rows))
    moves = 0
    for event in edits:
        op, start, stop, arg = event
        t.need(0 <= start <= stop <= len(rows), "piece range")
        digest.update(op.encode("ascii"))
        put(start)
        put(stop)
        if op == "replace":
            supply(arg)
            received += sum(map(len, arg))
        else:
            t.need(op == "move" and 0 <= arg <= len(rows) - (stop - start), "move index")
            moves += 1
            put(arg)
        rows = app.apply_copy(rows, event)
        visits += len(rows)
        payload += sum(map(len, rows))
        answers.append(app.reference(name, rows))
    return dict(stages=len(stages), initial=len(initial), edits=len(edits), moves=moves,
                visits=visits, full_bytes=payload, supplied_bytes=received,
                input_sha256=digest.hexdigest(), output_sha256=t.fingerprint(answers)), answers


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def compare(got, answers, where):
    t.need(type(got) is list and len(got) == len(answers), (where, "reply count"))
    for i, (a, b) in enumerate(zip(got, answers)):
        t.need(same(a, b), (where, "reply", i))


def counted(fn, counts, i):
    def step(data):
        counts["stages"][i] += 1
        if i == 0:
            counts["bytes"] += len(data)
        return fn(data)
    return step


def work(method, name, sample, answers):
    stages, initial, edits = sample
    counts = dict(stages=[0] * len(stages), bytes=0)
    if method == "Shared":
        counts["merges"] = 0
    wrapped = tuple(counted(fn, counts, i) for i, fn in enumerate(stages))
    engine = build(method, name, wrapped, copy_pieces(initial), counts)
    got = [engine.value()]
    for event in edits:
        got.append(engine.apply(copy_event(event)))
    if method == "Shared":
        counts["cache"] = dict(engine.store.stats._asdict())
    elif method == "LRU":
        stats = engine.cached.cache_info()
        t.need(stats.misses == counts["stages"][0], "LRU misses")
        counts["cache"] = dict(hits=stats.hits, misses=stats.misses, entries=stats.currsize,
                               evictions=stats.misses - stats.currsize if CAPACITY else 0)
    del engine
    compare(got, answers, method)
    return counts


def allocations(method, name, sample, answers):
    """Charge for byte objects still retained by the producer or a result cache."""
    stages, initial, edits = sample
    gc.collect()
    t.need(not tracemalloc.is_tracing(), "disable existing allocation tracing")
    tracemalloc.start(1)
    try:
        engine = build(method, name, stages, copy_pieces(initial))
        got = [engine.value()]
        for event in edits:
            got.append(engine.apply(copy_event(event)))
        live, peak = tracemalloc.get_traced_memory()
        del engine
    finally:
        tracemalloc.stop()
    compare(got, answers, (method, "allocation pass"))
    return dict(live=live, peak=peak)


def streams():
    for name in app.NAMES:
        for seed in SEEDS:
            sample = app.generate(name, seed)
            info, answers = metadata(name, sample)
            yield f"{name}/{seed}", name, sample, info, answers


def run_order(key, name, sample, answers):
    gc.collect()
    schedule = orders(key)
    ns = {m: [] for m in METHODS}
    for index, row in enumerate(schedule):
        for m in row:
            values, got = timed(m, name, sample)
            compare(got, answers, (key, m, index))
            del got
            if index:
                ns[m].append(values)
    return dict(order=schedule, ns=ns)


def measure():
    t.need(not tracemalloc.is_tracing(), "disable allocation tracing during timings")
    record = dict(schema=SCHEMA, runtime=e.platform_info(), sources=pins(),
                  capacity=CAPACITY, seeds=list(SEEDS), cases={})
    for key, name, sample, info, answers in streams():
        print(key, file=sys.stderr, flush=True)
        record["cases"][key] = dict(info=info, **run_order(key, name, sample, answers))
    # Keep all allocation tracing out of the timed experiment.
    for key, name, sample, info, answers in streams():
        row = record["cases"][key]
        t.need(info == row["info"], key)
        row["work"] = {m: work(m, name, sample, answers) for m in METHODS}
        row["memory"] = {m: allocations(m, name, sample, answers) for m in METHODS}
    return e.seal(record)


def verify(data, replay=False):
    record = e.unseal(data)
    t.need(set(record) == {"schema", "runtime", "sources", "seeds", "capacity", "cases"}
           and record["schema"] == SCHEMA and record["sources"] == pins()
           and t.wire(record["seeds"]) == t.wire(list(SEEDS))
           and type(record["capacity"]) is int and record["capacity"] == CAPACITY, "header")
    e.check_platform(record["runtime"])
    seen = set()
    for key, name, sample, info, answers in streams():
        row = record["cases"][key]
        t.need(key not in seen and set(row) == {"info", "order", "ns", "memory", "work"}
               and t.wire(row["info"]) == t.wire(info) and row["order"] == orders(key), key)
        seen.add(key)
        for field in ("ns", "memory", "work"):
            t.need(set(row[field]) == set(METHODS), (key, field))
        for m in METHODS:
            times = row["ns"][m]
            t.need(type(times) is list and len(times) == 8, "rounds")
            for pair in times:
                t.need(type(pair) is list and len(pair) == 2 and all(type(v) is int for v in pair)
                       and 0 < pair[1] <= pair[0], (key, m, "clock"))
            mem = row["memory"][m]
            t.need(set(mem) == {"live", "peak"} and type(mem["live"]) is type(mem["peak"]) is int
                   and 0 < mem["live"] <= mem["peak"], (key, m, "traced bytes"))
            counts = work(m, name, sample, answers)
            t.need(t.wire(counts) == t.wire(row["work"][m]), (key, m, "work"))
            if m in ("Independent", "Fused"):
                scale = 3 if m == "Independent" else 1
                t.need(counts["stages"] == [info["visits"] * scale] * info["stages"] and
                       counts["bytes"] == info["full_bytes"] * scale, (key, m, "full scans"))
            if replay:
                stages, initial, edits = sample
                engine = build(m, name, stages, copy_pieces(initial))
                results = [engine.value()]
                for event in edits:
                    results.append(engine.apply(copy_event(event)))
                del engine
                compare(results, answers, (m, "replay"))
    t.need(seen == set(record["cases"]) and len(seen) == len(app.NAMES)*len(SEEDS), "stream count")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--verify", nargs="+", type=Path)
    mode.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or args.measure != bool(args.out) or (args.out and args.out.exists()):
        parser.error("enable checks and use a new --out path only for --measure")
    if args.measure:
        obj = measure()
        verify(obj)
        t.save(args.out, obj)
    else:
        for path in args.verify or args.replay:
            verify(t.read(path), bool(args.replay))
            print("Verified" if args.verify else "Replayed", path.name)


if __name__ == "__main__":
    main()
