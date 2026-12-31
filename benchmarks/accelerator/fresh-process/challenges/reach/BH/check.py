"""Check the public case format and independent reachability properties."""

from collections import deque
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reachable(graph, s, t):
    queue = deque((s,))
    seen = {s}
    while queue:
        v = queue.popleft()
        if v == t:
            return True
        for w in graph[v]:
            if w not in seen:
                seen.add(w)
                queue.append(w)
    return False


def validate():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    records = {}
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, graph, requests = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in records
        assert type(graph) is tuple and len(graph) <= 4096
        assert type(requests) is tuple and len(requests) <= 240
        for row in graph:
            assert type(row) is tuple
            assert all(type(v) is int and 0 <= v < len(graph) for v in row)
        assert sum(map(len, graph)) <= 16000
        for pair in requests:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(v) is int and 0 <= v < len(graph) for v in pair)
        if len(graph) >= 64:
            half = len(requests) // 2
            assert requests[half:] == tuple((t, s) for s, t in requests[:half])
        else:
            assert len(set(requests)) == len(graph) ** 2
        records[label] = graph, requests
    return records


def check_small(records):
    table = {}
    for label, (graph, requests) in records.items():
        if len(graph) <= 13:
            answers = {(s, t): reachable(graph, s, t) for s, t in requests}
            assert all(answers[v, v] for v in range(len(graph)))
            table[label] = answers
    for name, reverse in (("diamond", "reverse"), ("sink", "source")):
        assert all(table[reverse][t, s] == value
                   for (s, t), value in table[name].items())
    probes = ((0, 3), (3, 0), (1, 2), (2, 1), (2, 2))
    assert tuple(table["diamond"][q] for q in probes) == (True, False, False, False, True)
    assert tuple(table["one_arm"][q] for q in probes) == (True, False, False, True, True)
    assert table["sink"][0, 3] and table["sink"][6, 3]
    assert not table["sink"][0, 6] and not table["sink"][6, 0]
    assert not table["broken"][0, 12] and not table["broken"][12, 0]


def check_profiles(records):
    neither, both = (False, False), (True, True)
    mixed = {neither, both, (True, False), (False, True)}
    for name, expected in (
        ("pocket", mixed),
        ("alternating", mixed - {both}),
        ("hub", mixed - {neither}),
        ("islets", mixed),
    ):
        graph, queries = records[name]
        outcomes = {(reachable(graph, s, t), reachable(graph, t, s))
                    for s, t in queries[:len(queries) // 2]}
        assert outcomes == expected, name


def check_return(records):
    before, queries = records["long"]
    after, repeated = records["long_return"]
    assert queries == repeated and len(queries) == 240
    assert len(before) == len(after) == 4096
    (a,) = (v for v in range(len(before)) if before[v] != after[v])
    assert before[a] == after[a][:-1]
    b = after[a][-1]
    assert (a, b) in queries and (b, a) in queries
    assert not reachable(before, a, b) and reachable(before, b, a)

    # Any newly reachable pair has a simple path using the new edge once.
    transitions = set()
    for s, t in queries[::11] + queries[116:120] + queries[-4:]:
        old = reachable(before, s, t)
        new = reachable(after, s, t)
        assert new == (old or (reachable(before, s, a) and reachable(before, b, t)))
        transitions.add((old, new))
    assert transitions == {(False, False), (False, True), (True, True)}


if __name__ == "__main__":
    records = validate()
    check_small(records)
    check_profiles(records)
    check_return(records)
    print("12 deterministic graph cases passed shape, direction and return-edge checks")
