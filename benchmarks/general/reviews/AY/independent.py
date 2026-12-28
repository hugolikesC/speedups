"""Reorder independent conjunctions with known additive work per predicate."""

from dataclasses import dataclass
from itertools import accumulate, islice, permutations, product


@dataclass
class Work:
    widths: int = 0
    pilots: int = 0
    indexed: int = 0
    hint_tests: int = 0
    hint_writes: int = 0
    scans: int = 0
    states: int = 0
    candidates: int = 0
    backsteps: int = 0
    copied: int = 0
    writes: int = 0
    used: int = 0


def fixed(checks, rows):
    return [all(check(row) for check in checks) for row in rows]


def previous(checks, rows, work):
    """Try the most recent rejector once. Never accumulate reorderings."""
    out, hint = [], -1
    for row in rows:
        if hint >= 0:
            work.hint_tests += 1
            if not checks[hint](row):
                out.append(False)
                continue
        for i, test in enumerate(checks):
            work.indexed += 1
            if i != hint and not test(row):
                hint = i
                work.hint_writes += 1
                out.append(False)
                break
        else:
            out.append(True)
    return out


def _unit(checks, hist, work):
    """Standalone implementation of the unit-cost backwards sweep."""
    order = list(checks)
    work.copied += len(order)
    gain, best = 0, hist[-1]
    for j in range(len(order) - 1, 0, -1):
        work.scans += 1
        if best > hist[j - 1]:
            gain += best - hist[j - 1]
            order[j], order[j - 1] = order[j - 1], order[j]
            work.writes += 2
        else:
            best = hist[j - 1]
    return order, gain


def _weighted(checks, hist, sums, cap, work, threshold):
    """DP on positive first-failure endpoints. States store exclusive ends."""
    # Each state is (end, cumulative failures, best gain, rotation parent).
    dp = [(0, 0, 0, None)]
    for r, h in enumerate(hist):
        work.scans += 1
        if not h:
            continue
        _, seen, best, _ = dp[-1]
        parent = None
        cost = sums[r + 1] - sums[r]
        if cap is None or cost <= cap:
            for j, (left, prior, gain, _) in enumerate(dp):
                work.candidates += 1
                value = gain + h * (sums[r] - sums[left]) - cost * (seen - prior)
                if value > best:
                    best, parent = value, j
        dp.append((r + 1, seen + h, best, parent))
        work.states += 1

    gain = dp[-1][2]
    if gain < threshold:
        return checks, gain
    order = list(checks)
    work.copied += len(order)
    j = len(dp) - 1
    while j:
        end, _, _, parent = dp[j]
        work.backsteps += 1
        if parent is None:
            j -= 1
            continue
        left = dp[parent][0]
        leader = order[end - 1]
        for i in range(end - 1, left, -1):
            order[i] = order[i - 1]
        order[left] = leader
        work.writes += end - left
        j = parent
    return order, gain


def blocks(checks, rows, work, costs=None, cap=None):
    """Use costs=None for the unit sweep. Otherwise give one fixed cost per slot."""
    n, m = len(rows), len(checks)
    if n < 128 or not 2 <= m <= 512:
        return fixed(checks, rows)
    if costs is not None:
        sums = list(accumulate(costs, initial=0))
        work.widths += m
    stream, out = iter(rows), []
    for start in range(0, n, 512):
        size = min(n - start, 512)
        if size < 128:
            out.extend(fixed(checks, stream))
            break
        hits, passed = [0] * m, 0
        work.pilots += 1
        for row in islice(stream, 32):
            for i, test in enumerate(checks):
                work.indexed += 1
                if not test(row):
                    hits[i] += 1
                    out.append(False)
                    break
            else:
                passed += 1
                out.append(True)
        order = checks
        if passed + hits[0] < 32:
            if costs is None:
                plan, gain = _unit(checks, hits, work)
            else:
                plan, gain = _weighted(checks, hits, sums, cap, work, 32)
            if gain >= 32:
                order = plan
                work.used += 1
        for row in islice(stream, size - 32):
            for test in order:
                if not test(row):
                    out.append(False)
                    break
            else:
                out.append(True)
    return out


def cases():
    # One 32-row period, identical pass positions and first-failure totals.
    def period(failures):
        it = iter(failures)
        return [None if i % 8 == 7 else next(it) for i in range(32)]

    yield "runs", (1,) * 16, period([14] * 14 + [15] * 14) * 16
    yield "alternating", (1,) * 16, period([14, 15] * 14) * 16
    yield "reservations", (1,) + (2,) * 10 + (96,), period([0, 11, 11, 11] * 7) * 16
    yield "density", (1, 32, 1, 16), period([0] * 4 + [2] * 3 + [3] * 21) * 16
    yield "reversal", (1,) * 7 + (48,), [7] * 32 + [0] * 480
    yield "broad", (1,) * 32, list(range(32)) * 16


def shipments(widths, failures):
    # Each product needs 4 units per bin on average. Vary individual stocks.
    rows = []
    for t, reject in enumerate(failures):
        row = []
        for i, width in enumerate(widths):
            base = 2 if i == reject else 5
            row.append(tuple(base + (t + i + j) % 3 - 1 for j in range(width)))
        rows.append((t, tuple(row)))
    return tuple(rows)


def probes(widths, n):
    calls, cells = [0] * n, [0] * n

    def make(i, minimum):
        def check(row):
            t, stock = row
            calls[t] += 1
            cells[t] += len(stock[i])
            return sum(stock[i]) >= minimum
        return check

    return tuple(make(i, 4 * w) for i, w in enumerate(widths)), calls, cells


def samples():
    for name, widths, failures in cases():
        yield name, widths, shipments(widths, failures), [i is None for i in failures]

    # Every truth vector, including co-failures and duplicate payloads.
    widths = (1, 4, 2, 13, 3)
    options = product((0, 5), repeat=len(widths))
    batch = tuple(tuple((v,) * w for v, w in zip(row, widths)) for row in options)
    rows = tuple(enumerate((batch + batch[::-1]) * 18))
    expected = [all(bins[0] for bins in row) for _, row in rows]
    for n in (0, 1, 127, 128, 511, 512, 513, 639, 640, 1152):
        yield None, widths, rows[:n], expected[:n]


def run(target=None):
    print("case method pass calls cells", *vars(Work()))
    saved = []
    for name, widths, rows, expected in samples():
        for method in ("fixed", "previous", "sweep", "weighted", "cap8"):
            checks, calls, cells = probes(widths, len(rows))
            work = Work()
            if method == "fixed":
                mask = fixed(checks, rows)
                base_calls, base_cells = calls, cells
            elif method == "previous":
                mask = previous(checks, rows, work)
            elif method == "sweep":
                mask = blocks(checks, rows, work)
                if target is not None:
                    original, counts, reads = probes(widths, len(rows))
                    other = target.adaptive(original, rows)
                    assert other == mask and counts == calls and reads == cells
                    saved.append((other, expected))
            else:
                mask = blocks(checks, rows, work, widths, 8 if method == "cap8" else None)
            assert mask == expected
            assert all(x <= y + 1 for x, y in zip(calls, base_calls))
            if method == "cap8":
                assert all(x <= y + 8 for x, y in zip(cells, base_cells))
            saved.append((mask, expected))
            if name:
                print(name, method, sum(mask), sum(calls), sum(cells), *vars(work).values())
    assert all(answer == expected for answer, expected in saved)


def exhaustive():
    """Check the unrestricted and capped weighted objectives by brute force."""
    cases_checked = 0
    for m in range(1, 5):
        slots = tuple(range(m))
        feasible = [q for q in permutations(slots)
                    if all(pos <= slot + 1 for pos, slot in enumerate(q))]
        for costs in product((1, 3), repeat=m):
            sums = list(accumulate(costs, initial=0))
            for cap in (None, 1):
                orders = [q for q in feasible if cap is None or
                          all(costs[i] <= cap or pos >= i for pos, i in enumerate(q))]
                for hist in product((0, 1, 2), repeat=m):
                    def score(q):
                        total = seen = 0
                        for i in q:
                            seen += costs[i]
                            total += seen * hist[i]
                        return total

                    order, gain = _weighted(slots, hist, sums, cap, Work(), 0)
                    assert tuple(order) in orders
                    assert score(order) == min(map(score, orders)) == score(slots) - gain
                    cases_checked += 1
    print("exhaustive plans checked", cases_checked)


if __name__ == "__main__":
    run()
    exhaustive()
