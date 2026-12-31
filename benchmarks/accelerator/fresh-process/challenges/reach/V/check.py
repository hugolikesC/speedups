"""Check the public case contract and selected reachability answers."""

import re
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    by_label = {}
    for entry in batch:
        assert type(entry) is tuple and len(entry) == 3
        name, graph, requests = entry
        assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", name)
        assert name not in by_label
        assert type(graph) is tuple and 1 <= len(graph) <= 4096
        assert type(requests) is tuple and len(requests) <= 240
        for row in graph:
            assert type(row) is tuple
            assert all(type(v) is int and 0 <= v < len(graph) for v in row)
        assert sum(map(len, graph)) <= 16000
        for pair in requests:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(v) is int and 0 <= v < len(graph) for v in pair)
        by_label[name] = graph, requests
    return by_label


def reachable(graph, source):
    seen = {source}
    queue = deque((source,))
    while queue:
        for neighbor in graph[queue.popleft()]:
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)
    return seen


def reference(graph, probes):
    return tuple(t in reachable(graph, s) for s, t in probes)


def check_twins(batch, prefix, n):
    joined, probes = batch[prefix + "-touch"]
    split, other = batch[prefix + "-apart"]
    assert len(joined) == len(split) == n and probes == other
    middle = (n + 1) // 2
    assert tuple(i for i in range(n) if joined[i] != split[i]) == (n - 2,)
    assert joined[n - 2] == (n - 1, middle - 1)
    assert split[n - 2] == (n - 1, middle)
    assert len(probes) == (n * n if n == 7 else 240)
    before = reference(joined, probes)
    after = reference(split, probes)
    assert before == tuple(s <= t or 1 <= t < s < n - 1 for s, t in probes)
    changes = tuple(1 <= t < middle <= s < n - 1 for s, t in probes)
    assert any(changes) and changes == tuple(a != b for a, b in zip(before, after))


def main():
    batch = validate()
    assert reference(*batch["isolated"]) == (True,)
    assert reference(*batch["loop-gap"]) == (
        True, True, False,
        False, True, False,
        False, False, True,
    )
    check_twins(batch, "small", 7)
    check_twins(batch, "deep", 4096)
    bridge, _ = batch["back-bridge"]
    assert reference(bridge, ((6, 1), (1, 7), (7, 4), (8, 1))) == (
        True, False, True, False
    )
    assert reference(*batch["idle-ring"]) == ()
    assert reachable(batch["tail-loop"][0], 256) == {255, 256}
    copies, _ = batch["reversed-copies"]
    assert sum(map(len, copies)) == 16000
    assert reachable(copies, 1) == {1, 2}
    assert len(reachable(copies, 0)) == 4000
    graph, _ = batch["interleaved"]
    for source in (0, 1):
        assert reachable(graph, source) == set(range(source, 4095, 2))
    permuted, _ = batch["permuted"]
    assert len(reachable(permuted, 0)) == 4093
    # The final three positions form a cycle after relabeling.
    assert reachable(permuted, 3837) == {3325, 3581, 3837}
    print("12 deterministic graph cases passed shape and reachability checks")


if __name__ == "__main__":
    main()
