"""Check record shape, reversal and representative answers by direct scans."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(rows, query):
    left, right, low, high = query
    count = total = 0
    for i in range(left, right):
        key, weight = rows[i]
        if low <= key < high:
            count += 1
            total += weight
    return count, total


def validate(case):
    assert type(case) is tuple and len(case) == 3
    label, rows, requests = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
    assert type(rows) is tuple and len(rows) <= 4096
    assert type(requests) is tuple and len(requests) <= 240
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
    for query in requests:
        assert type(query) is tuple and len(query) == 4
        assert all(type(x) is int for x in query)
        left, right, low, high = query
        assert 0 <= left <= right <= len(rows)
        assert all(-(1 << 31) <= x < (1 << 31) for x in (low, high))


def sample(rows, requests):
    if len(rows) <= 100:
        return requests
    # Select whole quartets symmetrically in both directions.
    last = len(requests) // 4 - 1
    groups = (0, last // 3, last - last // 3, last)
    return tuple(q for k in groups for q in requests[4 * k:4 * k + 4])


def check_pair(forward, backward):
    name, rows, requests = forward
    assert backward == (name + "-back", rows, requests[::-1])
    subset = sample(rows, requests)
    answers = tuple(reference(rows, q) for q in subset)
    reverse = tuple(reference(backward[1], q) for q in sample(*backward[1:]))
    assert reverse == answers[::-1] and reverse != answers
    assert answers[0] == (0, 0) and answers[1][0] >= 2 and answers[1][1] == 0
    a, b, lo, hi = subset[1]
    weights = tuple(w for key, w in rows[a:b] if lo <= key < hi)
    assert min(weights) < 0 < max(weights)

    if name == "pair":
        assert answers == ((0, 0), (2, 0), (1, 7), (1, -7), (0, 0), (0, 0), (2, 0))
    elif name == "signed-edges":
        assert answers == ((0, 0), (3, 0), (1, -2147483648), (0, 0),
                           (2, 4294967294), (2, -4294967296), (0, 0), (7, -2))
    elif name == "interleaved":
        assert answers[:6] == ((0, 0), (2, 0), (4, 0), (6, 0), (1, 0), (9, 0))
    else:
        for pos in range(0, len(answers), 4):
            empty, both, one, other = answers[pos:pos + 4]
            assert empty == (0, 0) and both[0] >= 2 and both[1] == 0
            if name == "split-halves":
                assert both[0] == 2 * one[0] == 2 * other[0]
                assert one[1] == -other[1] > 2147483647
            elif name == "nested":
                assert both[0] - 1 == one[0] == other[0]
                assert one[1] == -other[1] < 0
            else:
                assert name == "shifted" and other == both
                assert one[0] == both[0] - 1 and one[1] < 0


if __name__ == "__main__":
    suite = tuple(cases())
    assert len(suite) == 12 and suite == tuple(cases())
    for case in suite:
        validate(case)
    assert len({case[0] for case in suite}) == 12
    assert len({len(r) for _, r, q in suite if len(r) >= 3000 and len(q) >= 200}) >= 2
    for i in range(0, 12, 2):
        check_pair(suite[i], suite[i + 1])
    print("All twelve cases and six reversal checks passed")
