"""Validate the family and check boundary lanes by independent traversal."""

import os
import re
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def reachable(graph, start):
    seen = {start}
    queue = deque((start,))
    while queue:
        for nxt in graph[queue.popleft()]:
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def check_lanes(label, graph, queries):
    kind, ns, nt = label.split("-")
    assert kind in ("apart", "up", "down")
    sources = {s for s, _ in queries}
    targets = {t for _, t in queries}
    assert (len(sources), len(targets)) == (int(ns), int(nt))
    base = next(b for b in (8, 32, 64, 128) if abs(len(sources) - b) <= 1)
    for ids in (sources, targets):
        assert abs(len(ids) - base) <= 1
        assert max(ids) - min(ids) + 1 == len(ids)
        pivot = min(ids) + base - 1
        assert pivot > 0 and (pivot & (pivot - 1)) == 0
        assert max(ids) == pivot + len(ids) - base
    assert sources.isdisjoint(targets)
    assert len(set(queries)) < len(queries)
    if kind != "apart":
        width = max(len(sources), len(targets))
        assert len(set(queries[:width])) < width

    # Check both ends and the lanes just below and above the packing boundary.
    first_s, first_t = min(sources), min(targets)
    for i in dict.fromkeys((0, 1, base - 2, len(sources) - 2, len(sources) - 1)):
        found = reachable(graph, first_s + i)
        for target in targets:
            j = target - first_t
            expected = i == j or (kind == "up" and i < j) or (kind == "down" and i > j)
            assert (target in found) == expected, (label, i, j)


def verify():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    labels = set()
    large = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, graph, queries = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in labels
        labels.add(label)
        assert type(graph) is tuple and 1 <= len(graph) <= 4096
        assert type(queries) is tuple and len(queries) <= 240
        for row in graph + queries:
            assert type(row) is tuple
            assert all(type(v) is int and 0 <= v < len(graph) for v in row)
        assert sum(map(len, graph)) <= 16000
        assert all(len(request) == 2 for request in queries)
        if len(graph) >= 2048 and len(queries) == 240:
            large += 1
        if label == "zero-step":
            assert tuple(t in reachable(graph, s) for s, t in queries) == (True, True)
        elif label == "tiny-3-5":
            expected = (True, True, True, False, True, False, False, True)
            assert tuple(t in reachable(graph, s) for s, t in queries) == expected
        else:
            check_lanes(label, graph, queries)
    assert large >= 2


if __name__ == "__main__":
    verify()
    print("All twelve graph cases passed structural and reachability checks.")
