"""Differential and exhaustive tests against min-max Floyd-Warshall."""

import argparse
import itertools
import json
import math
from random import Random

if __package__:
    from .thresholds import MergeHistory, Network, Queries, ThresholdIndex, Traversal, UnionSweep
    from .workloads import CASES, generate
else:
    from thresholds import MergeHistory, Network, Queries, ThresholdIndex, Traversal, UnionSweep
    from workloads import CASES, generate

BACKENDS = (Traversal, UnionSweep, MergeHistory, ThresholdIndex)


def equal(got, want, label):
    if got != want:
        raise AssertionError(f"{label} yielded {got!r}, expected {want!r}")


def oracle(n, edges):
    # Independent all-pairs dynamic program, no sorting or disjoint sets.
    paths = [[math.inf] * n for _ in range(n)]
    for u in range(n):
        paths[u][u] = -math.inf
    for u, v, w in edges:
        paths[u][v] = paths[v][u] = min(paths[u][v], w)
    for k in range(n):
        for a in range(n):
            for b in range(n):
                paths[a][b] = min(paths[a][b], max(paths[a][k], paths[k][b]))
    return paths


def verify(n, edges, raw, counts):
    net = Network(n, iter(edges))
    paths = oracle(n, edges)
    packet = net.queries(iter(raw))
    counts["graphs"] += 1
    counts["threshold_queries"] += len(raw)
    counts["bottlenecks"] += n * n
    want = [paths[u][v] <= limit for u, v, limit in raw]
    equal(net.sweep_once(packet), want, "one-off sweep")
    equal(net.sweep_once(iter(raw)), want, "one-off iterator")
    for limit in sorted({limit for _, _, limit in raw}):
        labels = net.partition(limit)
        equal(len(labels), n, "label count")
        for u in range(n):
            for v in range(n):
                equal(labels[u] == labels[v], paths[u][v] <= limit, "partition")
                counts["label_comparisons"] += 1
    sample = list(range(0, len(raw), max(1, len(raw) // 7)))
    for i in sample:
        equal(net.connected_once(*raw[i]), want[i], "one-off query")
        equal(net.sweep_once([raw[i]]), [want[i]], "singleton sweep")
    for impl in BACKENDS:
        name = impl.__name__
        index = impl(net)
        got = index.batch(packet)
        equal(got, want, name)
        equal(all(type(value) is bool for value in got), True, name + " boolean output")
        got.clear()
        equal(index.batch(iter(raw)), want, name + " repeat")
        equal(index.batch([]), [], name + " empty")
        for i in sample:
            equal(index.connected(*raw[i]), want[i], name + " scalar")
        if impl is ThresholdIndex:
            for u in range(n):
                for v in range(n):
                    equal(index.bottleneck(u, v), paths[u][v], "minimum edge limit")
        if impl is MergeHistory:
            verify_history(index)


def verify_history(index):
    for v in range(index.n):
        depth = 0
        while index.parent[v] != -1:
            parent = index.parent[v]
            if index.death[parent] < index.death[v]:
                raise AssertionError("Merge times decrease towards a root")
            depth += 1
            if depth >= index.n.bit_length():
                raise AssertionError("A history link did not double the component size")
            v = parent


def exhaustive(rng, quick, counts):
    for n in range(4 if quick else 5):
        pairs = list(itertools.combinations(range(n), 2))
        for values in itertools.product((None, -1, 2), repeat=len(pairs)):
            edges = [(u, v, w) for (u, v), w in zip(pairs, values) if w is not None]
            rng.shuffle(edges)
            raw = [(u, v, limit) for limit in (-2, -1, 0, 1, 2, 3)
                   for u in range(n) for v in range(n)]
            rng.shuffle(raw)
            verify(n, edges, raw, counts)
            counts["exhaustive_graphs"] += 1


def randomized(rng, quick, counts):
    values = [-(10**3000), -1.3, -1, -0.0, 0, 1, 2, 2.5, 2**53 + 1, 1e300, 10**3000]
    for trial in range(24 if quick else 160):
        n = rng.randrange(1, 14)
        edges = [(rng.randrange(n), rng.randrange(n), rng.choice(values))
                 for _ in range(rng.randrange(2 * n * n + 1))]
        if edges:
            a, b, w = edges[-1]
            edges.extend(((a, b, w), (b, a, w)))
        cuts = [rng.choice(values)] if trial % 5 == 0 else values
        raw = [(u, v, limit) for limit in cuts for u in range(n) for v in range(n)]
        if trial % 3 == 0:
            rng.shuffle(raw)
        elif trial % 3 == 1:
            raw.reverse()
        verify(n, edges, raw, counts)
    verify(4, [(1, 0, 2**53 + 1), (2, 3, -10**3000)],
           [(0, 1, float(2**53)), (0, 1, 2**53 + 1), (0, 3, 10**3000),
            (3, 2, -10**3000)], counts)


def long_merges(quick, counts):
    n = 512 if quick else 8192
    chain = Network(n, ((i, i + 1, i) for i in range(n - 1)))
    history, index = MergeHistory(chain), ThresholdIndex(chain)
    verify_history(history)
    raw = [(0, j, j - cut) for j in range(1, n) for cut in (1, 2)]
    want = [limit >= j - 1 for _, j, limit in raw]
    packet = chain.queries(raw)
    equal(history.batch(packet), want, "long chain history")
    equal(index.batch(packet), want, "long chain index")
    equal(UnionSweep(chain).batch(packet), want, "long chain sweep")
    for j in range(1, n):
        equal(index.bottleneck(j, 0), j - 1, "chain bottleneck")
    edges, rows = generate("balanced", n, 24, 1, 71)
    net = Network(n, edges)
    balanced = MergeHistory(net)
    verify_history(balanced)
    v, depth = n - 1, 0
    while balanced.parent[v] != -1:
        v, depth = balanced.parent[v], depth + 1
    equal(depth, n.bit_length() - 1, "balanced depth")
    known = [(u ^ v).bit_length() - 1 for u, v, _ in rows[0]]
    want = [k < 0 or 1 << k <= limit for k, (_, _, limit) in zip(known, rows[0])]
    for impl in BACKENDS:
        equal(impl(net).batch(rows[0]), want, impl.__name__ + " balanced")
    counts["long_graph_vertices"] = n
    counts["threshold_queries"] += len(raw) + len(want)
    counts["bottlenecks"] += n - 1
    counts["graphs"] += 2


def invalid(counts):
    def reject(func, *args):
        try:
            func(*args)
        except ValueError:
            counts["invalid_inputs"] += 1
            return
        raise AssertionError(f"Invalid input accepted by {func.__name__}")

    for n in (-2, 1.0, True):
        reject(Network, n, [])
        reject(Queries, n, [])
    edges = [[0, 1, 3], [0, 0, 2]]
    net = Network(2, edges)
    packet = net.queries(edges)
    edges[0][2] = 100
    equal(net.edges, ((0, 1, 3),), "network snapshot")
    equal(packet.rows[0], (0, 1, 3), "queries snapshot")
    wrong = Queries(3, [])
    reject(net.sweep_once, wrong)
    impls = [impl(net) for impl in BACKENDS]
    for impl in impls:
        reject(impl.batch, wrong)
    for value in (True, math.inf, -math.inf, math.nan, "1", None):
        reject(Network, 2, [(0, 0, value)])
        reject(net.partition, value)
        reject(net.queries, [(0, 1, value)])
        reject(net.connected_once, 0, 0, value)
        for impl in impls:
            reject(impl.connected, 0, 0, value)
            reject(impl.batch, [(0, 1, value)])
    for u in (-1, 2, 0.0, False, None):
        reject(Network, 2, [(u, 1, 0)])
        reject(net.queries, [(1, u, 0)])
        reject(net.connected_once, u, 1, 0)
        reject(impls[-1].bottleneck, u, 1)
        for impl in impls:
            reject(impl.connected, 1, u, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    counts = dict(graphs=0, exhaustive_graphs=0, threshold_queries=0,
                  bottlenecks=0, invalid_inputs=0, label_comparisons=0)
    rng = Random(7319)
    exhaustive(rng, args.quick, counts)
    randomized(rng, args.quick, counts)
    for case in CASES:
        for n in (2, 11, 16):
            edges, packets = generate(case, n, 50, 2, 819)
            verify(n, edges, packets[0] + packets[1], counts)
    long_merges(args.quick, counts)
    invalid(counts)
    counts["ok"] = True
    print(json.dumps(counts, sort_keys=True) if args.json else "Passed " +
          ", ".join(f"{k}={v}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
