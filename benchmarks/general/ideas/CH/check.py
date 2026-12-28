"""Independent truth-table tests and per-prefix accounting checks."""

from itertools import product

from experiment import direct, examples, select


def _verify(masks, weights, q):
    n = len(weights)
    rows = list(enumerate(masks))
    full = (1 << n) - 1
    want = [r for r in rows if r[1] == full]
    visited = []
    pos = work = base = previous = 0

    def predicate(i):
        def check(row):
            assert row is rows[pos] and i not in visited
            visited.append(i)
            return bool(row[1] & (1 << i))
        return check

    def audit(seen, probes, hit, scan, changed, extra, floor, credit):
        nonlocal pos, work, base, previous
        failures = full ^ rows[pos][1]
        stop = (failures & -failures).bit_length() if failures else n
        d = sum(weights[:stop])
        w = sum(weights[i] for i in visited)
        assert visited[0] == 0 and probes <= seen <= 2
        assert floor <= d and w <= floor + extra
        assert 0 <= credit <= 2 * q * max(weights)
        assert q * extra <= previous
        assert q * w <= (q + 1) * d + previous - credit
        previous = credit
        base += d
        work += w
        assert q * work <= (q + 1) * base
        pos += 1
        visited.clear()

    checks = tuple(predicate(i) for i in range(n))
    got = select(iter(rows), checks, weights, q, audit)
    assert pos == len(rows) and got == want
    assert all(x is y for x, y in zip(got, want))


def main():
    for n in range(4):
        tests = tuple((lambda row, i=i: bool(row & (1 << i))) for i in range(n))
        rows = list(range(1 << n)) * 2
        assert select(iter(rows), tests) == direct(rows, tests) == [(1 << n) - 1] * 2
        assert select((), tests) == []
    for masks in product(range(16), repeat=3):
        _verify(masks, (1, 1, 1, 1), 1)
        _verify(masks, (1, 7, 2, 4), 1)
        _verify(masks, (1, 1, 1, 9), 0)
    # Interleave single, multiple, and no failures with replacement and ties.
    cycle = (31, 27, 23, 15, 29, 31, 7, 0, 31, 31, 31)
    for q in (1, 2, 8, 32):
        for weights in ((1, 1, 1, 1, 1), (5, 1, 17, 8, 2), (1, 50, 2, 3, 1)):
            _verify(cycle * 50, weights, q)
    for _, rows, tests, weights in examples():
        masks = [sum(int(f(x)) << i for i, f in enumerate(tests)) for x in rows]
        _verify(masks, weights, 8)
    print("Passed 12288 triple streams, 12 longer streams, all demo prefixes and small cases.")


if __name__ == "__main__":
    main()
