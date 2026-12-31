"""Validate challenge inputs and compare selected answers with plain search."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(batches):
    assert len(batches) == 12
    by_label = {}
    for batch in batches:
        assert type(batch) is tuple and len(batch) == 3
        label, graph, queries = batch
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in by_label
        assert type(graph) is tuple and len(graph) <= 4096
        assert type(queries) is tuple and len(queries) <= 240
        for row in graph:
            assert type(row) is tuple
            assert all(type(v) is int and 0 <= v < len(graph) for v in row)
        assert sum(map(len, graph)) <= 16000
        for pair in queries:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(v) is int and 0 <= v < len(graph) for v in pair)
        if len(graph) <= 9:
            assert len(queries) == len(set(queries)) == len(graph) ** 2
        by_label[label] = graph, queries
    return by_label


def reachable(graph, source, target):
    seen = {source}
    pending = {source}
    while pending:
        v = pending.pop()
        if v == target:
            return True
        for w in graph[v]:
            if w not in seen:
                seen.add(w)
                pending.add(w)
    return False


def check_small(data):
    for label in ("lone", "isolates", "loops"):
        graph, queries = data[label]
        for s, t in queries:
            assert reachable(graph, s, t) == (s == t)
    both = (0, 1)
    four = (0, 1, 2, 3)
    for label, rows in (
        ("last-exit", (four, (1,), (2, 3), (3,), (4,))),
        ("back-link", (both, both, four, four, (4,))),
        ("shared-sink", (four, (1, 3), (2, 3), (3,), (4,))),
    ):
        graph, queries = data[label]
        for s, t in queries:
            assert reachable(graph, s, t) == (t in rows[s])


def sample(batch, expected):
    graph, queries = batch
    assert len(queries) == len(expected) == 240
    for start in (0, 114, 234):
        for i in range(start, start + 6):
            assert reachable(graph, *queries[i]) is expected[i], (i, queries[i])


def check_pairs(data):
    graph, queries = data["isolated-targets"]
    assert data["isolated-sources"] == (graph, tuple((t, s) for s, t in queries))
    destinations = {w for row in graph for w in row}
    assert all(s != t and not graph[t] and t not in destinations for s, t in queries)
    for label in ("isolated-targets", "isolated-sources"):
        sample(data[label], (False,) * 240)

    before, queries = data["gate-closed"]
    after, other = data["gate-open"]
    assert queries == other
    assert after == before[:2046] + (before[2046] + (2048,),) + before[2047:]
    for label, crosses in (("gate-closed", False), ("gate-open", True)):
        block = (crosses, False, True, False, True, True)
        boundary = (crosses, True, crosses, True, True, crosses)
        sample(data[label], block * 39 + boundary)

    simple, queries = data["fan-simple"]
    parallel, other = data["fan-parallel"]
    assert queries == other
    assert sum(map(len, simple)) == 4000 and sum(map(len, parallel)) == 16000
    assert tuple(map(set, simple)) == tuple(map(set, parallel))
    for label in ("fan-simple", "fan-parallel"):
        sample(data[label], (True, False, True, True, False, False) * 40)


if __name__ == "__main__":
    batches = tuple(cases())
    assert batches == tuple(cases())
    data = validate(batches)
    check_small(data)
    check_pairs(data)
    print("All 12 cases passed shape, repeatability, invariant and sampled reference checks.")
