"""Verify the two-bank examples independently and optionally time each method."""

import argparse
from itertools import combinations
from statistics import median
from time import perf_counter_ns

if __package__:
    from .fixtures import BLOCK, _direct, _walk, cases
else:
    from fixtures import BLOCK, _direct, _walk, cases


def _analyze(graph):
    """Propagate all possible source-path parities in topological order."""
    n = len(graph)
    incoming = [0] * n
    for row in graph:
        for v in row:
            if not 0 <= v < n:
                raise AssertionError("invalid endpoint")
            incoming[v] += 1
    ready = [u for u in range(n) if incoming[u] == 0]
    if ready != [0]:
        raise AssertionError("expected one source at stage 0")
    pending = incoming.copy()
    parity = bytearray(n)
    parity[0] = 1  # bit 0 for even paths, bit 1 for odd paths
    for u in ready:
        flipped = ((parity[u] & 1) << 1) | (parity[u] >> 1)
        for v in graph[u]:
            parity[v] |= flipped
            pending[v] -= 1
            if not pending[v]:
                ready.append(v)
    if len(ready) != n or 0 in parity:
        raise AssertionError("cyclic or unreachable stages")
    return 3 not in parity, incoming


def _finish(gen):
    steps = 0
    while True:
        try:
            value = next(gen)
        except StopIteration as stop:
            return stop.value, steps
        if value is not None:
            raise AssertionError("unexpected yield")
        steps += 1


def _small():
    # All forward-edge DAGs through five vertices with a unique source.
    count = 0
    for n in range(1, 6):
        pairs = list(combinations(range(n), 2))
        for mask in range(1 << len(pairs)):
            edges = [edge for i, edge in enumerate(pairs) if mask & (1 << i)]
            if len({v for _, v in edges}) != n - 1:
                continue
            graph = [[] for _ in range(n)]
            for u, v in edges:
                graph[u].append(v)
            feasible = any(all(((bits >> u) ^ (bits >> v)) & 1 for u, v in edges)
                           for bits in range(1 << n))
            results = [_analyze(graph)[0], _direct(graph)]
            results.extend(_finish(_walk(graph, fifo))[0] for fifo in (True, False))
            if any(answer is not feasible for answer in results):
                raise AssertionError((graph, feasible, results))
            count += 1
    print(count, "small graphs matched exhaustive assignment")


def _times(direct, methods, expected):
    # Every invocation starts fresh and runs alone to completion.
    runs = [direct] + [lambda f=f: _finish(f())[0] for f in methods.values()]
    samples = [[] for _ in runs]
    for r in range(9):
        for i in range(len(runs)):
            index = (r + i) % len(runs)
            start = perf_counter_ns()
            actual = runs[index]()
            elapsed = perf_counter_ns() - start
            if actual is not expected:
                raise AssertionError("answer changed during calibration")
            samples[index].append(elapsed / 1000)
    return [round(median(values), 2) for values in samples]


def _check_bounds(case, counts, n):
    # The final partial or full block returns without yielding.
    if case == 0:
        bounds = ((1, 2555), (8942, n))
    elif case == 1:
        bounds = ((13551, n), (1, 295))
    else:
        bounds = ((n, n), (n, n))
    for steps, (low, high) in zip(counts, bounds, strict=True):
        if not (low - 1) // BLOCK <= steps <= (high - 1) // BLOCK:
            raise AssertionError((case, steps, low, high))


def check(seed, timing=False):
    _small()
    entries = list(cases(seed))
    if len(entries) != 3 or len({name for name, _, _ in entries}) != 3:
        raise AssertionError("expected three named inputs")
    clean = entries[-1][1].args[0]
    degrees = _analyze(clean)[1], list(map(len, clean))
    for i, (name, direct, methods) in enumerate(entries):
        graph = direct.args[0]
        if list(methods) != ["queue", "stack"] or any(
                make.args[0] is not graph for make in methods.values()):
            raise AssertionError("methods must receive the same input")
        expected, incoming = _analyze(graph)
        if expected is not (i == 2) or direct() is not expected:
            raise AssertionError((name, "unexpected result"))
        if (incoming, list(map(len, graph))) != degrees:
            raise AssertionError("degree sequences differ")
        if (not 17910 <= len(graph) <= 30174 or max(map(len, graph)) > 3 or
                max(incoming) > 3 or sum(incoming) != len(graph) + 514):
            raise AssertionError("unexpected graph dimensions")
        changed = sum(a != b for a, b in zip(graph, clean, strict=True))
        if changed != (0 if expected else 2):
            raise AssertionError("unexpected number of rewired paths")
        counts = []
        for make in methods.values():
            actual, steps = _finish(make())
            if actual is not expected or not 0 < steps <= (len(graph) - 1) // BLOCK:
                raise AssertionError((name, actual, steps))
            survivor, cancelled = make(), make()
            if next(survivor) is not None:
                raise AssertionError("unexpected payload")
            for _ in range(max(1, steps // 2)):
                next(cancelled)
            cancelled.close()
            rest, remaining = _finish(survivor)
            if rest is not expected or remaining + 1 != steps:
                raise AssertionError("interference after cancellation")
            counts.append(steps)
        _check_bounds(i, counts, len(graph))
        print(name, len(graph), "stages, answer", expected, "queue/stack yields", counts)
        if timing:
            print("  Isolated medians in us, direct/queue/stack", _times(direct, methods, expected))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--time", action="store_true", help="also time the isolated methods")
    args = parser.parse_args()
    check(args.seed, args.time)
