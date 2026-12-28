"""Stable conjunction filtering with two recent rejection witnesses."""

from itertools import accumulate


def direct(rows, checks):
    out = []
    for row in rows:
        for test in checks:
            if not test(row):
                break
        else:
            out.append(row)
    return out


def select(rows, checks, weights=None, q=8, audit=None):
    """Use positive integral call weights. q=0 disables the overrun guard."""
    n = len(checks)
    if n < 3:
        return direct(rows, checks)
    if weights is None:
        weights = (1,) * n
    prefix = tuple(accumulate(weights))
    cap = 2 * q * max(weights)
    credit = 0
    hints = ()
    out = []
    for row in rows:
        seen = probes = scan = extra = 0
        hit = changed = False
        if not checks[0](row):
            floor = prefix[0]
        else:
            passed = ()
            risk = 0
            for j in hints:
                seen += 1
                if q * (risk + weights[j]) > credit:
                    continue
                risk += weights[j]
                probes += 1
                if not checks[j](row):
                    # The second original check might also have rejected.
                    hit = True
                    floor = prefix[1]
                    extra = max(0, risk - weights[1])
                    break
                passed += (j,)
            else:
                # Only true probes were skipped, so the direct stop is known.
                for i in range(1, n):
                    if i in passed:
                        continue
                    if not checks[i](row):
                        if i > 1 and i not in hints:
                            hints = (i,) + hints[:1]
                            changed = True
                        break
                else:
                    out.append(row)
                    i = n - 1
                scan = i
                floor = prefix[i]
                for j in passed:
                    if j > i:
                        extra += weights[j]
        credit = min(cap, credit + floor - q * extra)
        if audit is not None:
            audit(seen, probes, hit, scan, changed, extra, floor, credit)
    return out


def _measure(rows, checks, weights, q):
    # Test-only counters surround actual invocations of the original checks.
    counts = [0] * len(checks)

    def counted(i, test):
        def run(row):
            counts[i] += 1
            return test(row)
        return run

    wrapped = tuple(counted(i, test) for i, test in enumerate(checks))
    totals = [0] * 7

    def audit(*fields):
        assert fields[-1] >= 0
        for i, value in enumerate(fields[:-1]):
            totals[i] += value

    if q is None:
        out = direct(rows, wrapped)
    else:
        out = select(rows, wrapped, weights, q, audit)
    calls = sum(counts)
    work = sum(c * w for c, w in zip(counts, weights))
    return out, calls, work, totals


def examples():
    m = 24
    ones = (1,) * m
    # Facet filters. Many missing requirements co-occur on the same item.
    flags = tuple((lambda x, bit=1 << i: bool(x & bit)) for i in range(m))
    full = (1 << m) - 1
    late = full ^ (1 << (m - 1))
    missing_first_23 = 1 << (m - 1)
    yield "facets", ([missing_first_23] * 6 + [late] * 3 + [full]) * 100, flags, ones

    # Clip points to a convex region. The last two planes cut opposite corners.
    normals = ([(100, 0), (-100, 0), (0, 100), (0, -100)] +
               [(a*x, b*y) for a, b in ((97, 26), (87, 50), (50, 87), (26, 97))
                for x in (-1, 1) for y in (-1, 1)] +
               [(71, 71), (-71, -71), (71, -71), (-71, 71)])
    inside = tuple((lambda p, a=a, b=b: a*p[0] + b*p[1] <= 10000)
                   for a, b in normals)
    yield "clip", ([(72, -72), (-72, 72)] * 9 + [(0, 0), (1, 1)]) * 50, inside, ones

    # Resource quotas by department. Each sum consumes a fixed number of items.
    widths = (1,) * 22 + (4, 8)

    rules = tuple((lambda row, i=i: sum(row[i]) <= 100) for i in range(m))
    good = tuple((1,) * width for width in widths)
    wrong = good[:-1] + ((15,) * 8,)
    early = (good[0], (101,)) + good[2:]
    both = early[:-1] + wrong[-1:]
    yield "quotas", ([wrong] * 18 + [good, early]) * 50, rules, widths
    yield "shift", [wrong] * 100 + [early] * 900, rules, widths
    yield "hidden", [wrong] + [both] * 999, rules, widths
    yield "rotate", [full ^ (1 << i) for i in (2, 3, 4)] * 333, flags, ones
    yield "accept", [full] * 1000, flags, ones


def main():
    print("case rows kept direct(calls/work) eager(calls/work) guarded(calls/work)"
          " seen probes hits scan updates excess floor")
    for name, rows, checks, weights in examples():
        expected, dc, dw, _ = _measure(rows, checks, weights, None)
        eager, ec, ew, _ = _measure(rows, checks, weights, 0)
        guarded, gc, gw, counts = _measure(rows, checks, weights, 8)
        assert expected == eager == guarded
        assert 8 * gw <= 9 * dw
        print(name, len(rows), len(expected), f"{dc}/{dw}", f"{ec}/{ew}",
              f"{gc}/{gw}", *counts)


if __name__ == "__main__":
    main()
