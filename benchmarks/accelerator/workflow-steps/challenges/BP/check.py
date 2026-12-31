"""Check independently by composing pairs of equal-length walks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def compose(nxt, cost, queries):
    positions = [start for start, _ in queries]
    totals = [0] * len(queries)
    longest = max((k for _, k in queries), default=0)
    span = 1
    while span <= longest:
        # The current maps describe exactly span steps from every state.
        for i, (_, k) in enumerate(queries):
            if k & span:
                state = positions[i]
                totals[i] += cost[state]
                positions[i] = nxt[state]
        span *= 2
        if span <= longest:
            cost = tuple(a + cost[b] for a, b in zip(cost, nxt))
            nxt = tuple(nxt[b] for b in nxt)
    return tuple(zip(positions, totals))


def validate(nxt, cost, queries, expected):
    assert all(type(part) is tuple for part in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    assert len(queries) == len(expected) <= 64
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and 0 <= pair[0] < n
        assert type(pair[1]) is int
    assert all(0 <= k <= 10**15 for _, k in queries)
    assert len(set(cost[:1024])) == 1


def main():
    records = tuple(cases())
    assert len(records) == 8
    labels = set()
    for record in records:
        assert type(record) is tuple and len(record) == 5
        label, nxt, cost, queries, expected = record
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 32 and label not in labels
        labels.add(label)
        validate(nxt, cost, queries, expected)
        actual = compose(nxt, cost, queries)
        assert actual == expected, label
        for (start, k), answer in zip(queries, expected):
            if k <= 3:
                total = 0
                for _ in range(k):
                    total += cost[start]
                    start = nxt[start]
                assert answer == (start, total)
        if label == "late short change":
            assert sum(k for _, k in queries) == 67
            assert len(set(queries[:57])) == 1 and queries[57] != queries[0]
        else:
            assert any(k == 10**15 for _, k in queries)
        if label == "free tail toll":
            by_query = dict(zip(queries, expected))
            assert by_query[0, 4095] == (4095, 0)
            assert by_query[0, 4096] == (4096, 0)
            assert by_query[0, 4097] == (4097, 1000000)
        if label == "shorter feeder":
            assert len(set(queries[:49])) == 49
            assert len(set(expected[:49])) == 1 and expected[49] != expected[0]
        if label == "twin approaches":
            assert min(total for _, total in expected) < -(2**63)
            assert max(total for _, total in expected) >= 2**63
        if label == "neighboring periods":
            seen = set()
            for first, period in enumerate((1023, 1024, 1025)):
                x, gain = first, 0
                for _ in range(period):
                    assert x not in seen
                    seen.add(x)
                    gain += cost[x]
                    x = nxt[x]
                assert x == first and gain == 0
            assert len(seen) == len(nxt)
        if label == "one per lap":
            assert sum(cost) == 1 and expected[0] == (2500, 200000000000)
            assert len(set(queries[:52])) == 1 and expected[52] != expected[0]


if __name__ == "__main__":
    main()
