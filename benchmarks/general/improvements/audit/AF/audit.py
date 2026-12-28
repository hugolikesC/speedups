"""Bounded independent checks for offline route, schedule and signal batches."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, combinations_with_replacement, product
import sys


OPEN = 1 << 64
MAX = OPEN - 1


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, data, queries = payload
    plans = []
    if kind == "route":
        # Enumerate complete paths, including parallel alternatives.
        stack = [(0, OPEN, 0)]
        while stack:
            v, bound, cost = stack.pop()
            if v == len(data) - 1:
                plans.append((bound, cost))
            for w, capacity, fee in data[v]:
                stack.append((w, min(bound, capacity), cost + fee))
        return tuple(min((c for b, c in plans if b >= x), default=None)
                     for x in queries)

    if kind == "schedule":
        jobs = sorted(data)
        for size in range(len(jobs) + 1):
            for chosen in combinations(jobs, size):
                gap = min((b[0] - a[1] for a, b in zip(chosen, chosen[1:])),
                          default=OPEN)
                plans.append((gap, sum(job[2] for job in chosen)))
        return tuple(max(c for b, c in plans if b >= x) for x in queries)

    if kind != "signal":
        raise ValueError(kind)
    if not data:
        return (0,) * len(queries)
    # Enumerate cut masks independently of greedy or forced boundaries.
    for mask in range(1 << (len(data) - 1)):
        start = widest = 0
        for end in range(1, len(data) + 1):
            if end == len(data) or mask & (1 << (end - 1)):
                part = data[start:end]
                widest = max(widest, max(part) - min(part))
                start = end
        plans.append((widest, 1 + mask.bit_count()))
    return tuple(min(c for b, c in plans if b <= x) for x in queries)


def clip_route(payload, solve):
    """Demonstration. Forward one unresolved interval to the unchanged solver."""
    kind, graph, queries = payload
    if not queries:
        return ()
    floor = min(queries)
    widest = [-1] * len(graph)
    price = [None] * len(graph)
    through = [-1] * len(graph)
    widest[0] = through[0] = OPEN
    price[0] = 0
    for i, edges in enumerate(graph):
        if widest[i] < floor:
            continue
        for j, cap, fee in edges:
            if cap < floor:
                continue
            # Best capacity and cheapest plan need not use the same path.
            widest[j] = max(widest[j], min(widest[i], cap))
            candidate = price[i] + fee
            bound = min(through[i], cap)
            if price[j] is None or candidate < price[j]:
                price[j], through[j] = candidate, bound
            elif candidate == price[j]:
                through[j] = max(through[j], bound)
    lo, hi = through[-1], widest[-1]
    pending = tuple(x for x in queries if lo < x <= hi)
    values = iter(solve((kind, graph, pending)) if pending else ())
    return tuple(price[-1] if x <= lo else None if x > hi else next(values)
                 for x in queries)


def bottleneck(m, first):
    # The two arms of the gate alternate capacities 1 and m. Every cut
    # has a crossing of capacity m, but neither arm carries a load above 1.
    graph = [[] for _ in range(2 * m + 5)]
    a, gate = (3, 0) if first else (0, 2 * m + 1)
    graph[gate].extend(((gate + 1, 1, 0), (gate + 2, m, 0)))
    graph[gate + 1].append((gate + 3, m, 0))
    graph[gate + 2].append((gate + 3, 1, 0))
    for i in range(m):
        left = a + 1 + i
        graph[a].append((left, m, 0))
        for j in range(m):
            cap = 1 + (i + j) % m
            graph[left].append((a + 1 + m + j, cap, (i + 1) * cap))
        graph[a + 1 + m + i].append((a + 2 * m + 1, m, 0))
    return "route", tuple(map(tuple, graph)), tuple(range(1, m + 1))


def edges_visited(fn, payload):
    # Separate diagnostic replay. The correctness runs use plain tuples.
    visits = [0]

    class Row(tuple):
        def __iter__(self):
            for edge in tuple.__iter__(self):
                visits[0] += 1
                yield edge

    kind, graph, queries = payload
    result = fn((kind, tuple(map(Row, graph)), queries))
    return visits[0], result


def cases():
    q = (2, 0, 3, 1, 1)
    positions = tuple(combinations(range(4), 2))
    for offers in product((None, (0, 0), (2, 1)), repeat=len(positions)):
        graph = [[] for _ in range(4)]
        for (i, j), offer in zip(positions, offers):
            if offer is not None:
                graph[i].append((j, *offer))
        yield "route", tuple(map(tuple, graph)), q
    yield "route", ((),), (MAX, 0, MAX)
    yield "route", ((), ()), ()
    yield "route", (((1, 1, 0), (1, MAX, MAX)), ((2, MAX, MAX),), ()), (MAX, 1, 2, 0, 2)
    yield "route", (((1, 1, 2), (1, 3, 2), (1, 3, 4), (1, 5, 6)),
                    ((2, 2, 1), (2, 4, 7)), ()), (6, 3, 1, 4, 5, 2, 4)

    jobs = ((0, 1, 0), (0, 1, 2), (0, 2, 4), (1, 2, 2),
            (1, 3, 5), (2, 3, 2), (4, 5, 1), (5, 6, 4))
    for n in range(5):
        for chosen in combinations_with_replacement(jobs, n):
            yield "schedule", chosen[::-1], q
    yield "schedule", ((MAX - 1, MAX, MAX), (0, 1, MAX)), (MAX - 2, MAX, 0)
    yield "schedule", ((0, 2, 4), (1, 2, 4), (3, 4, 1),
                       (7, 8, 6), (9, 10, 1), (15, 16, 2)), q
    yield "schedule", (), ()

    for n in range(7):
        for samples in product((-1, 0, 2), repeat=n):
            yield "signal", samples, q
    yield "signal", (-MAX, 0, MAX, -MAX, MAX, MAX, 0), (MAX, MAX - 1, 0, MAX)
    yield "signal", (4, 1, 2, 4, 3, 5, 9, 10, 9, 7, 6), (4, 1, 5, 0, 2, 3, 1)
    yield "signal", (1,), ()


def check(actual, expected, context):
    if (type(actual) is not tuple or
            any(a is not None and type(a) is not int for a in actual) or
            actual != expected):
        raise AssertionError((context, "expected", expected, "received", actual))


def main(trial_path, improved_path):
    trial = load("trial", trial_path)
    target = load("target", improved_path)

    def clipped(job):
        return clip_route(job, target.improved)

    saved = []
    totals = {}
    algorithms = (trial.direct, trial.optimized, target.improved, clipped)

    def exercise(job):
        expected = reference(job)
        kind = job[0]
        totals[kind] = totals.get(kind, 0) + 1
        for fn in algorithms if kind == "route" else algorithms[:3]:
            actual = fn(job)
            context = kind, totals[kind], fn.__name__
            check(actual, expected, context)
            saved.append((actual, expected, context))
        return expected

    for job in cases():
        exercise(job)
    print("gate m | edge visits for direct, original sweep, improved, clipped")
    for m in (4, 8, 16, 32):
        for first in (True, False):
            job = bottleneck(m, first)
            expected = exercise(job)
            check(expected, (1,) + (None,) * (m - 1), ("gate", m, first))
            counts = []
            for fn in algorithms:
                count, actual = edges_visited(fn, job)
                check(actual, expected, (m, first, "diagnostic", fn.__name__))
                counts.append(count)
            print("first" if first else "last", m, *counts)
            # Permute requests, repeat the boundary and exclude the only
            # feasible load in a separate call.
            exercise((*job[:2], (m, 1, 1, 0, m, 2)))
            exercise((*job[:2], (MAX, 2, m, 2)))
    for actual, expected, context in saved:
        check(actual, expected, ("retained", context))
    print("PASS", totals, len(saved), "full saved replies rechecked")


if __name__ == "__main__":
    main(*sys.argv[1:])
