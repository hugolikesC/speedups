"""Small differential, accounting and cache-lifetime checks."""

from functools import lru_cache
from itertools import product
from random import Random

from experiment import METHODS, Chance, Plan, Work, _PLANS, outputs, trace


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def calculate(plan, code):
    value = plan.prepare(code)
    for stage in plan.stages:
        value = stage(value)
    return value


def reference(plan, inputs):
    initial, jobs, frames = inputs
    src = list(initial)
    snapshots = []
    for edits in [()] + frames:
        for slot, value in edits:
            src[slot] = value
        snapshots.append([calculate(plan, plan.select(src[a], src[b])) for a, b in jobs])
    return snapshots


def verify(plan, inputs, methods=METHODS, capacity=3, limit=512):
    expected = reference(plan, inputs)
    records = {}
    for name in methods:
        w = Work()
        actual = list(outputs(plan, *inputs, name, capacity=capacity, limit=limit, work=w))
        require(actual == expected, (name, "output"))
        require(len({id(row) for row in actual}) == len(actual), "aliased lists")
        require(w.output_refs == sum(map(len, expected)), "output volume")
        require(w.stages == (w.requests - w.hits) * len(plan.stages), "stage accounting")
        require(w.prepares == w.requests - (0 if name == "late" else w.hits), "prepares")
        bound = capacity * (2 if name == "double" else 1)
        require(0 <= w.admissions - w.evictions <= bound, "entries")
        require(0 <= w.retained_bytes <= w.peak_bytes <= bound * limit, "retention")
        link_bound = capacity * (2 if name == "current" else 1)
        live = w.link_stores - w.borrowed - w.stale - w.link_drops
        require(0 <= live <= link_bound, "links")
        require(w.touches + w.borrowed == w.hits, "hits")
        if name not in ("full", "delta"):
            require(w.probes == w.requests, "probes")
            actions = w.admissions + w.protected + w.oversize + w.bypass + w.touches
            require((w.link_stores if name == "current" else actions) == w.probes,
                    "probe disposition")
        records[name] = w
    return records


def check_links():
    plan = Plan(lambda x, y: x, lambda n: bytes([n]), ())
    jobs = [(i, i) for i in range(4)]
    # A link to row zero for 3 becomes stale when 4 overwrites that row.
    stale = ([1, 2, 1, 2], jobs, [[(0, 3)], [(0, 4)], [(1, 3)]])
    require(verify(plan, stale, capacity=2)["bounded"].stale == 1, "stale owner")
    fresh = ([1, 2, 1, 2], jobs, [[(0, 3)], [(1, 4)], [(3, 3)]])
    require(verify(plan, fresh, capacity=2)["bounded"].borrowed == 1, "live owner")
    retry = ([1, 2, 1, 2], jobs, [[(0, 3)], [(0, 1)], [(1, 3)]])
    counts = verify(plan, retry, capacity=2)
    require(counts["bounded"].promotions == 1 and counts["links"].promotions == 0,
            "renewed demand versus protected entry")
    for k in (1, 2, 5):
        codes, values, w = [None] * 7, [None] * 7, Work()
        memo = Chance(bytes, w, k, 6, (codes, values), gate=True)
        for i, key in enumerate([0, 0, 1, 2, 0, 3] * 8 + list(range(10)) * 4):
            slot = i % len(codes)
            result = memo(key, slot)
            require(result == bytes(key), "standalone cache")
            codes[slot], values[slot] = key, result
            require(max(len(memo.entries), len(memo.links)) <= k, "cache size")
            require(memo.entries.keys().isdisjoint(memo.links), "duplicate record")
            require(sum(len(v[0]) for v in memo.entries.values()) == w.retained_bytes,
                    "byte accounting")


def check_batches():
    plan = Plan(lambda a, b: (3 * a + b) % 11, bytes, (bytes.upper, bytes.lower))
    verify(plan, ([], [], [[], []]))
    for initial in product(range(3), repeat=3):
        jobs = [(0, 1), (2, 2), (1, 0), (0, 1)]
        frames = [[(0, x), (1, y), (0, y)] for x, y in product(range(3), repeat=2)]
        verify(plan, (initial, jobs, frames), capacity=1, limit=0)
    rng = Random(1)
    for count in range(1, 13):
        source = [rng.randrange(12) for _ in range(count)]
        jobs = [(rng.randrange(count), rng.randrange(count)) for _ in range(27)]
        frames = [[(rng.randrange(count), rng.randrange(12))
                   for _ in range(rng.randrange(9))] for _ in range(28)]
        verify(plan, (source, jobs, frames), capacity=count, limit=count)

    # Different source codes can yield identical prepared content.
    fold = Plan(lambda a, b: a, lambda key: bytes([key % 2]), (bytes.upper,))
    folded = ([0, 2, 4], [(0, 1), (1, 2), (2, 0)], [[]])
    record = verify(fold, folded)
    require(record["late"].hits == 2 and record["bounded"].hits == 0, "late sharing")

    deep = Plan(lambda x, y: x + y, bytes, (bytes.upper, bytes.lower) * 32)
    verify(deep, ([0, 1, 2], [(0, 1), (1, 2)], [[(1, 2)], [], [(2, 1)]]))
    a = outputs(plan, [1, 2], [(0, 1)], [[], [(0, 3)]])
    b = outputs(deep, [1, 2], [(0, 1)], [[]])
    first = next(a)
    first.clear()
    require(next(b) == [bytes(3)] and next(a) == [bytes(5)], "isolated snapshots")
    require(next(a) == [b""] and next(b) == [bytes(3)], "independent runs")


def capacities():
    plan = _PLANS["notice"]
    print("trace       K   early  double  bounded  borrowed")
    for name in ("mixed", "cohorts", "switch", "arrival", "revisit", "conflict"):
        initial, jobs, frames = inputs = trace(name)
        for k in (8, 16, 17, 18, 34):
            methods = ("early", "double", "bounded")
            records = verify(plan, inputs, methods, capacity=k)
            # These traces visit changed jobs in ascending order.
            cached = lru_cache(k)(lambda code: calculate(plan, code))
            src, previous = initial.copy(), [None] * len(jobs)
            for batch in [()] + frames:
                for slot, value in batch:
                    src[slot] = value
                for pos, (a, b) in enumerate(jobs):
                    code = plan.select(src[a], src[b])
                    if previous[pos] != code:
                        cached(code)
                        previous[pos] = code
            early = records["early"].prepares
            require(cached.cache_info().misses == early, "built-in LRU counts")
            main = records["bounded"]
            print(f"{name:10} {k:2} {early:7} {records['double'].prepares:7} "
                  f"{main.prepares:8} {main.borrowed:9}")


if __name__ == "__main__":
    check_links()
    check_batches()
    capacities()
    print("Checks passed.")
