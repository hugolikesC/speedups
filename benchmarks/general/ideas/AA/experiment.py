"""Demanded final values of ordered, independently clipped integer updates."""

from dataclasses import dataclass
from typing import NamedTuple


class Update(NamedTuple):
    start: int
    stop: int
    low: int
    high: int
    payload: object


@dataclass
class Counts:
    requests: int = 0
    distinct: int = 0
    proof_rows: int = 0
    proof_hits: int = 0
    shifts: int = 0
    restarts: int = 0
    rejected: int = 0
    certified: int = 0
    checkpoints: int = 0
    seeds: int = 0
    replay_rows: int = 0
    replay_hits: int = 0
    bypassed: int = 0
    calls: int = 0
    comparisons: int = 0


def _matches(keys, row, count):
    # Descending indices stay valid if the caller deletes the current key.
    lo, hi = 0, len(keys)
    while lo < hi:
        mid = (lo + hi) // 2
        count.comparisons += 1
        if keys[mid] < row.stop:
            lo = mid + 1
        else:
            hi = mid
    for i in range(lo - 1, -1, -1):
        count.comparisons += 1
        if keys[i] < row.start:
            break
        yield i, keys[i]


def _pull(rows, keys, cap, budget, count):
    active = keys.copy()
    need = dict.fromkeys(keys)
    fixed = {}
    ends = {}
    first = max(0, len(rows) - budget)
    for j in range(len(rows) - 1, first - 1, -1):
        if not active:
            break
        row = rows[j]
        count.proof_rows += 1
        for i, k in _matches(active, row, count):
            count.proof_hits += 1
            top, bottom = need[k] or (cap, 0)
            # Out-of-domain requirements are impossible. Never revive one.
            if top <= cap:
                top -= row.low
            if bottom >= 0:
                bottom -= row.high
            if top <= 0:
                fixed[k] = cap
            elif bottom >= cap:
                fixed[k] = 0
            elif top > cap and bottom < 0:
                if k not in ends and j > 0:
                    # Try once to prove a checkpoint just before this row.
                    # Its exact tail, including row j, will be replayed.
                    ends[k] = j
                    need[k] = None
                    count.restarts += 1
                    continue
                count.rejected += 1
            else:
                need[k] = top, bottom
                continue
            count.shifts += len(active) - i - 1
            del active[i], need[k]
    # Only a complete pass permits testing a remaining requirement on the seed.
    return fixed, need if count.proof_rows == len(rows) else {}, ends


def _clip(x, cap):
    return min(cap, max(0, x))


def _bounds(rows, keys, cap, values, first, count):
    """Full forward control from seeds, or a suffix from all possible states."""
    limits = {k: (values[k], values[k]) if k in values else (0, cap) for k in keys}
    fixed, ends = {}, {}
    for j in range(first, len(rows)):
        row = rows[j]
        count.proof_rows += 1
        for _, k in _matches(keys, row, count):
            count.proof_hits += 1
            a, b = limits[k]
            a, b = _clip(a + row.low, cap), _clip(b + row.high, cap)
            limits[k] = a, b
            if a == b:
                fixed[k] = a
                ends[k] = j + 1
    for k, (a, b) in limits.items():
        if a == b:
            fixed[k] = a
            ends.pop(k, None)
    return fixed, ends


def solve(rows, requests, cap, seed, delta, *, method="pull", budget=64):
    """Return (ordered values, operation counts). See idea.md for preconditions."""
    keys = sorted(set(requests))
    count = Counts(requests=len(requests), distinct=len(keys))
    if not keys:
        return [], count
    fixed, need, ends = {}, {}, {}
    if method == "pull":
        fixed, need, ends = _pull(rows, keys, cap, budget, count)
    elif method == "tail":
        fixed, ends = _bounds(rows, keys, cap, {}, max(0, len(rows) - budget), count)
    elif method not in ("direct", "bounds"):
        raise ValueError(method)

    values = {}
    for k in keys:
        if k in fixed:
            continue
        x = seed(k)
        count.seeds += 1
        if k in need:
            if need[k] is None:  # no match before the requested boundary
                fixed[k] = x
                continue
            top, bottom = need[k]
            if x >= top or x <= bottom:
                fixed[k] = cap if x >= top else 0
                continue
        values[k] = x

    if method == "bounds":
        fixed, ends = _bounds(rows, keys, cap, values, 0, count)
    values.update(fixed)
    cuts = {k: ends[k] for k in fixed if k in ends}
    count.checkpoints = len(cuts)
    count.certified = len(fixed) - len(cuts)
    pending = [k for k in keys if k not in fixed or k in cuts]
    if pending:
        first = min(cuts.get(k, 0) for k in pending)
        for j in range(first, len(rows)):
            row = rows[j]
            count.replay_rows += 1
            for _, k in _matches(pending, row, count):
                count.replay_hits += 1
                if cuts and j < cuts.get(k, 0):
                    count.bypassed += 1
                    continue
                x = values[k]
                # Even direct replay exploits pointwise bounds before decoding.
                if x + row.low >= cap:
                    values[k] = cap
                elif x + row.high <= 0:
                    values[k] = 0
                elif row.low == row.high:
                    values[k] = x + row.low
                else:
                    count.calls += 1
                    values[k] = _clip(x + delta(row, k), cap)
    return [values[k] for k in requests], count


# Demonstration. A rule adds its bias and one point per matching periodic test.
def initial(k):
    return k % 101


def points(row, k):
    return row.low + sum((k + row.payload * p) % (2 * p + 1) < p
                         for p in range(1, 13))


def example(case, revision):
    # Coordinates are snapshot-local. All labels and rule payloads can change.
    width = 1 << 20
    start = revision * width
    keys = [start + (2 * i + 1) * (width // 16) for i in range(8)]
    query = [keys[i] for i in (7, 2, 1, 5, 1, 4, 0, 6, 2, 3)]
    rows = []

    def add(left, right, bias):
        tag = 65537 * revision + len(rows)
        rows.append(Update(left, right, bias, bias + 12, tag))

    for i in range(4096):
        x = start + (131 * i + 91 * revision) % width
        add(x, x + 1, -6)
        if i % 64 == 0:
            add(start, start + width, -6)
    if case in ("split", "partial", "mixed"):
        for _ in range(5):
            add(start, start + width // 2, 20)
            add(start + width // 2, start + width, -32)
        if case != "split":
            add(keys[2], keys[4], -6)
        if case == "mixed":
            add(keys[3], keys[4], -6)
    elif case == "uncertain":
        add(start, start + width, -6)
        add(start, start + width, -6)
    elif case == "long":
        for _ in range(100):
            add(start, start + width, 1)
    else:
        raise ValueError(case)
    return rows, query


def demonstrate():
    for case in ("split", "partial", "mixed", "uncertain", "long"):
        totals = {m: Counts() for m in ("direct", "bounds", "tail", "pull")}
        for revision in range(3):
            rows, query = example(case, revision)
            reference = None
            for method, total in totals.items():
                result, counts = solve(rows, query, 100, initial, points, method=method)
                if reference is None:
                    reference = result
                elif result != reference:
                    raise AssertionError((case, revision, method, result, reference))
                for name, value in vars(counts).items():
                    setattr(total, name, getattr(total, name) + value)
        for method, total in totals.items():
            print(case, method, total)


if __name__ == "__main__":
    demonstrate()
