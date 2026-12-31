"""Shape checks and independent graph walks on selected requests."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def path(graph, source, target):
    pending = [source]
    visited = {source}
    while pending:
        v = pending.pop()
        if v == target:
            return True
        for w in graph[v]:
            if w not in visited:
                visited.add(w)
                pending.append(w)
    return False


def main():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    by_name = {}
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        name, graph, requests = case
        assert type(name) is str and re.fullmatch('[a-z][a-z0-9_-]{1,40}', name)
        assert name not in by_name
        assert type(graph) is tuple and 1 <= len(graph) <= 4096
        assert type(requests) is tuple and len(requests) <= 240
        assert sum(map(len, graph)) <= 16000
        for edges in graph:
            assert type(edges) is tuple
            assert all(type(v) is int and 0 <= v < len(graph) for v in edges)
        for request in requests:
            assert type(request) is tuple and len(request) == 2
            assert all(type(v) is int and 0 <= v < len(graph) for v in request)
        by_name[name] = graph, requests
    assert sum(len(g) >= 3000 and len(q) == 240 for g, q in by_name.values()) >= 2

    def results(name, count=None):
        graph, requests = by_name[name]
        return tuple(path(graph, s, t) for s, t in requests[:count])

    assert results("no_queries") == ()
    assert results("waiting") == (True, False, False, True)
    assert results("single_gate") == (False, True, True, True, False)
    assert results("interleaved") == tuple(
        s % 2 == 0 or t % 2 == 1 for s in range(4) for t in range(4)
    )

    # One added edge can create new paths but cannot remove an old path.
    old, q = by_name["fork"]
    new, q2 = by_name["return_link"]
    assert q == q2 and len(old) == len(new)
    assert all(b[:len(a)] == a for a, b in zip(old, new))
    assert sum(map(len, new)) == sum(map(len, old)) + 1
    before, after = results("fork"), results("return_link")
    assert (sum(before), sum(after)) == (57, 72)
    assert all(not a or b for a, b in zip(before, after))

    assert sum(results("two_chains")) == 24
    assert results("zigzag") == (True, False, False, True) * 30 + (False,) * 118
    assert results("hub") == ((True, False) * 3 + (False,) * 4) * 18
    assert results("wide_gate", 8) == (True, False, False, True) + (True,) * 4
    assert results("deep_chain", 8) == (True, False) * 4
    assert results("fork_chain", 6) == (False, False, True, False, True, False)
    print('All twelve graphs and selected path answers passed.')


if __name__ == '__main__':
    main()
