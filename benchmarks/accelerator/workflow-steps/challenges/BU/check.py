"""Check every ordered result using independently composed walk blocks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def schema(item):
    assert type(item) is tuple and len(item) == 5
    label, nxt, cost, queries, expected = item
    assert type(label) is str and 0 < len(label) <= 32
    assert label.isascii() and label.isprintable()
    assert type(nxt) is tuple and 1 <= len(nxt) <= 6000
    assert type(cost) is tuple and len(cost) == len(nxt)
    assert all(type(x) is int and 0 <= x < len(nxt) for x in nxt)
    assert all(type(v) is int and -1000000 <= v <= 1000000 for v in cost)
    assert type(queries) is tuple and 1 <= len(queries) <= 64
    assert type(expected) is tuple and len(expected) == len(queries)
    for pair in queries + expected:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)
        assert 0 <= pair[0] < len(nxt)
    assert all(0 <= steps <= 10**15 for _, steps in queries)


def compose(nxt, cost, queries):
    # Start with a block of one step. Concatenating two identical-length
    # blocks uses the first endpoint to locate the second block's charge.
    positions = [s for s, _ in queries]
    totals = [0] * len(queries)
    jumps, gains = nxt, cost
    longest = max(t for _, t in queries)
    length = 1
    while length <= longest:
        for i, (_, steps) in enumerate(queries):
            if steps & length:
                start = positions[i]
                totals[i] += gains[start]
                positions[i] = jumps[start]
        length *= 2
        if length <= longest:
            gains = [a + gains[end] for a, end in zip(gains, jumps)]
            jumps = [jumps[end] for end in jumps]
    return tuple(zip(positions, totals))


def simple(nxt, cost, start, steps):
    assert steps <= 6001
    total = 0
    current = start
    for _ in range(steps):
        total += cost[current]
        current = nxt[current]
    return current, total


def main():
    suite = tuple(cases())
    assert len(suite) == 8
    names, inputs, scores = set(), set(), set()
    cheap = duplicate = huge = False
    count = replayed = 0
    for item in suite:
        schema(item)
        label, nxt, cost, queries, expected = item
        assert label not in names and (nxt, cost, queries) not in inputs
        names.add(label)
        inputs.add((nxt, cost, queries))
        actual = compose(nxt, cost, queries)
        cheap |= sum(t for _, t in queries) < 20
        duplicate |= len(set(queries)) < len(queries)
        huge |= any(t == 10**15 for _, t in queries)
        assert len(actual) == len(expected)
        for i, (start, steps) in enumerate(queries):
            assert expected[i] == actual[i], (label, i, expected[i], actual[i])
            if steps <= 6001:
                assert expected[i] == simple(nxt, cost, start, steps), (label, i)
                replayed += 1
            scores.add(expected[i][1])
            count += 1
    for edge in (-2**63, 2**63 - 1):
        assert {edge - 1, edge, edge + 1} <= scores
    assert cheap and duplicate and huge
    print("Verified eight cases and", count, "ordered answers, including", replayed, "literal checks.")


if __name__ == "__main__":
    main()
