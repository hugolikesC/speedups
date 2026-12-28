"""Independent first-match checks for the price lookup application."""

from collections import Counter
from itertools import permutations

from workload import cases, project, special


def decimal(row):
    # Match printed ticket codes independently of the arithmetic projection.
    return f"{row[0]:02d}{row[1]:04d}"


def reference(rows, requests):
    printed = tuple(map(decimal, rows))
    result = []
    for code in requests:
        try:
            result.append(printed.index(str(code)))
        except ValueError:
            result.append(-1)
    return tuple(result)


def compare(rows, requests):
    expected = reference(rows, requests)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected
    for row in rows:
        key = project(row)
        assert type(key) is int and str(key) == decimal(row)
    return got


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
    assert jobs == cases(seed)
    assert jobs["ordinary"][0] == jobs["adverse"][0]
    for name, payload in jobs.items():
        assert type(payload) is tuple and len(payload) == 2
        rows, requests = payload
        assert type(rows) is tuple and 256 <= len(rows) <= 2048
        assert type(requests) is tuple and 12 <= len(requests) <= 96
        assert len(rows)*len(requests) <= 120000
        assert all(type(q) is int and -(1 << 30) <= q < 1 << 30 for q in requests)
        assert len({r[0] for r in rows}) == 48
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(1 << 30) <= v < 1 << 30 for v in row)
            dept, item, cents, source = row
            assert 10 <= dept <= 99 and 0 <= item < 10000
            assert cents > 0 and source in (0, 1)
        frequency = Counter(map(decimal, rows))
        duplicates = sum(n > 1 for n in frequency.values())
        assert duplicates > 0 and any(frequency[str(q)] > 1 for q in requests)
        assert len(set(requests)) > 1
        got = compare(rows, requests)
        missing = got.count(-1)
        assert missing == (2 if name == "ordinary" else 24)
        assert len(set(requests)) == (43 if name == "ordinary" else 48)
        assert all(rows[i][3] == 1 for q, i in zip(requests, got)
                   if frequency[str(q)] == 2)
        # Check that grouping and query order can both change.
        compare(rows[::2] + rows[1::2], requests[::-1])
        compare(rows[::-1], requests)
        assert got == compare(rows, requests)
        print(seed, name, len(rows), "rows,", duplicates, "repeated codes,",
              len(requests), "requests,", missing, "missing")
    return jobs


def edges():
    # Local number zero occurs in two departments. An earlier offer wins
    # even when a later offer is less expensive and the packet is interleaved.
    rows = ((10, 0, 800, 1), (99, 9999, 250, 0), (20, 0, 750, 0),
            (10, 0, 700, 1), (10, 0, 1000, 0), (10, 9999, 100, 0))
    requests = (100000, 999999, 200000, 109999, 100000, 100001,
                -1, 0, (1 << 30)-1, -(1 << 30))
    assert compare(rows, requests) == (0, 1, 2, 5, 0, -1, -1, -1, -1, -1)
    for order in permutations(rows[:5]):
        compare(order, requests)
    assert compare(rows[1:], (100000,)) == (2,)
    assert compare(rows, ()) == ()
    assert compare((), (100000, 100000)) == (-1, -1)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks")
    first, second = generated(1), generated(2)
    for name in first:
        assert first[name][0] != second[name][0] and first[name][1] != second[name][1]
    edges()
    print("Ordered first matches, exact types and boundary cases passed.")
