"""Validate the generator, transpose relation and selected reachability answers."""

from collections import Counter
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reachable(graph, source, target):
    """Search from scratch for a single pair, allowing a path of length zero."""
    stack = [source]
    seen = {source}
    while stack:
        u = stack.pop()
        if u == target:
            return True
        for v in graph[u]:
            if v not in seen:
                stack.append(v)
                seen.add(v)
    return False


def validate(triple):
    assert type(triple) is tuple and len(triple) == 3
    label, graph, requests = triple
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
    assert type(graph) is tuple and 0 < len(graph) <= 4096
    assert type(requests) is tuple and 0 < len(requests) <= 240
    assert all(type(row) is tuple for row in graph)
    assert sum(map(len, graph)) <= 16000
    assert all(type(pair) is tuple and len(pair) == 2 for pair in requests)
    for row in graph + requests:
        assert all(type(v) is int and 0 <= v < len(graph) for v in row)
    frequencies = set(Counter(requests).values())
    assert frequencies == ({1, 2} if label.startswith("deep_") else {2, 3})


def verify_pair(original, mirror):
    label, graph, queries = original
    other_label, transpose, swapped = mirror
    assert label.endswith("_in") and other_label == label[:-3] + "_out"
    assert len(graph) == len(transpose)
    assert Counter((v, u) for u, row in enumerate(graph) for v in row) == Counter(
        (u, v) for u, row in enumerate(transpose) for v in row
    )
    assert len({s for s, _ in queries}) > len({t for _, t in queries})
    assert swapped == tuple((t, s) for s, t in reversed(queries))
    k = len(set(queries))
    assert len(set(queries[:k])) == k
    replayed = set(queries[k:])
    original_order = tuple(q for q in queries[:k] if q in replayed)
    assert tuple(dict.fromkeys(queries[k:])) != original_order

    # Check all small requests and sample both ends of each large batch.
    size = len(queries)
    indices = range(size) if len(graph) <= 193 else (*range(16), *range(size - 16, size))
    seen = {}
    for i in indices:
        s, t = queries[i]
        answer = reachable(graph, s, t)
        assert answer == reachable(transpose, *swapped[size - 1 - i])
        assert answer == seen.setdefault((s, t), answer)
    assert set(seen.values()) == {True, False}
    if label == "middle_in":
        assert tuple(seen[q] for q in queries) == (
            True, False, True, False, True, True, True, True
        )
    if label == "bridge_in":
        assert seen[4, 7] and seen[4, 15] and not seen[5, 15]
    if label == "deep_in":
        assert k == 208 and queries[k:] == queries[:32][::-1]
        assert tuple(seen[q] for q in queries[:4]) == (True, True, False, False)


def main():
    batch = tuple(cases())
    assert len(batch) == 12
    again = tuple(cases())
    assert batch == again
    for triple in batch + again:
        validate(triple)
    assert len({label for label, _, _ in batch}) == 12
    assert sum(len(g) >= 4000 and len(q) == 240 for _, g, q in batch) >= 2
    for original, mirror in zip(batch[::2], batch[1::2]):
        verify_pair(original, mirror)
    print("12 cases passed shape, repetition, transpose and reference checks")


if __name__ == "__main__":
    main()
