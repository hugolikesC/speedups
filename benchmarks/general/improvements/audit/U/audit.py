"""Check immutable scalar decisions and count a descending queue's suffix work."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _reference(kind, data, limit):
    if kind == "jobs":
        left = limit
        picked = []
        for index, duration in enumerate(data):
            if duration <= left:
                left -= duration
                picked.append(index)
        return tuple(picked)
    if kind == "wrap":
        ends = []
        start = 0
        while start < len(data):
            # The first item of a row is mandatory even when oversized.
            left = limit - data[start]
            end = start + 1
            while end < len(data) and data[end] <= left:
                left -= data[end]
                end += 1
            ends.append(end)
            start = end
        return tuple(ends)

    # Relax all enabled edges synchronously. After k rounds this includes
    # exactly the minimum distances obtainable with at most k links.
    n = len(data)
    dist = [0] + [n] * (n - 1)
    for _ in range(n - 1):
        new = dist.copy()
        for u, row in enumerate(data):
            for v, delay in row:
                if delay <= limit:
                    new[v] = min(new[v], dist[u] + 1)
        if new == dist:
            break
        dist = new
    return tuple(-1 if d == n else d for d in dist)


def _tree_jobs(costs, requests):
    """Independent integer demonstration of leftmost affordable suffix search."""
    n = len(costs)
    base = 1 << (max(n, 1) - 1).bit_length()
    minimum = [1 << 256] * (2 * base)
    minimum[base:base + n] = costs
    for i in range(base - 1, 0, -1):
        minimum[i] = min(minimum[2 * i], minimum[2 * i + 1])

    tests = 0

    def search(i, lo, hi, start, left):
        nonlocal tests
        tests += 1
        if minimum[i] > left:
            return n
        if hi == lo + 1:
            return lo
        mid = (lo + hi) // 2
        if start < mid:
            hit = search(2 * i, lo, mid, start, left)
            if hit < n:
                return hit
        return search(2 * i + 1, mid, hi, start, left)

    chosen = list(range(n))
    spent = sum(costs)
    answers = dict.fromkeys(requests)
    reply = None
    pops = searches = 0
    for limit in sorted(answers, reverse=True):
        if spent > limit:
            while spent > limit:
                lost = chosen.pop()
                spent -= costs[lost]
                pops += 1
            # The last item popped was the earliest lost admission.
            cursor = lost + 1
            while cursor < n and spent < limit:
                searches += 1
                j = search(1, 0, base, cursor, limit - spent)
                if j == n:
                    break
                chosen.append(j)
                spent += costs[j]
                cursor = j + 1
            reply = tuple(chosen)
        elif reply is None:
            reply = tuple(chosen)
        answers[limit] = reply
    result = tuple(answers[q] for q in requests)
    return result, (base - 1, pops, searches, tests)


def _check(name, payload, actual, expected):
    if (type(actual) is not tuple or
            any(type(row) is not tuple or any(type(x) is not int for x in row)
                for row in actual)):
        raise AssertionError((name, "wrong nested type", payload, actual))
    if actual != expected:
        raise AssertionError((name, "different answers", payload, expected, actual))


def _small_sequences():
    # Query every boundary in varying order. Repeated requests must survive.
    for n in range(6):
        for seq in product((1, 2, 4), repeat=n):
            limits = tuple(range(sum(seq) + 2))
            batch = limits[::2][::-1] + limits[1::2] + (limits[-1], 0)
            for kind in ("jobs", "wrap"):
                yield kind, seq, batch


def _graphs():
    # All six directed non-loop edges are absent, free or cost two.
    pairs = tuple((u, v) for u in range(3) for v in range(3) if u != v)
    for labels in product((None, 0, 2), repeat=len(pairs)):
        rows = [[], [], []]
        for (u, v), delay in zip(pairs, labels):
            if delay is not None:
                rows[u].append((v, delay))
        yield tuple(map(tuple, rows))


def _limits():
    high = (1 << 256) - 1
    mixed = (high, 0, high - 1, 2, 1, high, 3, high - 2)
    for kind in ("wrap", "jobs"):
        for data in ((), (1,), (high + 1,), (high - 1, 1, 2, high + 1, 1)):
            for queries in ((), (high,), (0, 0, 0), mixed):
                yield kind, data, queries
    # Different routes first reach the final vertex at different depths.
    graph = (((1, 0), (2, 2), (3, high), (3, high + 1), (4, high + 1)),
             ((2, 0), (0, 0)), ((3, 0), (3, 2)), ((3, 0),), ())
    for data in (((),), graph):
        for queries in ((), (0,), (high, high), mixed):
            yield "hops", data, queries


def _queue(m, tail, gap):
    # A sentinel, m target jobs, a descending tail, then one cheap job.
    costs = tuple(gap * x for x in range(m + tail + 1, 0, -1)) + (1,)
    indices = tuple(range(1, m + 1, 2)) + tuple(range(2, m + 1, 2))[::-1]
    requests = tuple(costs[j] + 1 + (j - 1) % (gap - 1) for j in indices)
    expected = tuple((j, len(costs) - 1) for j in indices)
    return ("jobs", costs, requests), expected


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Supply trial.py and improved.py in that order")
    original = _load("original", sys.argv[1])
    candidate = _load("candidate", sys.argv[2])
    saved = []
    counts = {"jobs": 0, "wrap": 0, "hops": 0}

    def verify(payload, invariant=None):
        kind, data, requests = payload
        expected = tuple(_reference(kind, data, q) for q in requests)
        if invariant is not None:
            _check("metamorphic relation", payload, expected, invariant)
        answers = [("direct", original.direct(payload)), ("improved", candidate.improved(payload))]
        stats = None
        if kind == "jobs":
            result, stats = _tree_jobs(data, requests)
            answers.append(("tree demonstration", result))
        for name, actual in answers:
            _check(name, payload, actual, expected)
        saved.append((payload, answers, expected))
        counts[kind] += 1
        return expected, stats

    for payload in _small_sequences():
        kind, data, queries = payload
        expected, _ = verify(payload)
        # With integer thresholds, q and the upper end of its scaled unit
        # interval make exactly the same decisions.
        scale = 1 << 248
        scaled = tuple(x * scale for x in data)
        moved = tuple((q + 1) * scale - 1 for q in queries[::-1])
        verify((kind, scaled, moved), expected[::-1])

    limits = (2, 0, 3, 1, 0, 2)
    for graph in _graphs():
        expected, _ = verify(("hops", graph, limits))
        # Reordering arcs and adding loops and dominated parallel arcs changes
        # when vertices are encountered but cannot improve any distance.
        augmented = tuple(((i, 0),) + tuple((v, d + 1) for v, d in row) + row[::-1]
                          for i, row in enumerate(graph))
        verify(("hops", augmented, limits[::-1]), expected[::-1])
    for payload in _limits():
        verify(payload)

    for m, tail, gap in ((32, 0, 2), (128, 0, 2), (128, 896, 2), (128, 896, 13)):
        payload, expected = _queue(m, tail, gap)
        _, stats = verify(payload, expected)
        n = len(payload[1])
        # Each suffix starts at the new first admission j and reaches the
        # final job. Count its body executions from the proven queue shape.
        probes = sum(n - row[0] for row in expected)
        assert probes == m * (tail + 2) + m * (m - 1) // 2
        build, pops, searches, tests = stats
        assert searches == 2 * m and pops == n + 2 * (m - 1)
        print(f"m={m} tail={tail} gap={gap} direct={n*m} "
              f"derived_suffix_probes={probes} rejections={probes - 2*m} "
              f"tree_build={build} pops={pops} searches={searches} node_tests={tests}")

    for payload, answers, expected in saved:
        for name, actual in answers:
            _check("retained " + name, payload, actual, expected)
    print(f"PASS {sum(counts.values())} batches {counts}, all retained answers checked")


if __name__ == "__main__":
    main()
