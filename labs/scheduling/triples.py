"""Sufficient certificate that every feasible bin holds at most two jobs."""

from bisect import bisect_right
from heapq import nsmallest
from typing import Iterable


def _frontier(rows, size):
    """Keep jobs with fewer than three earlier weak dominators."""
    smallest = [size + 1] * 3
    kept = []
    for w, s in sorted(rows):
        if s < smallest[2]:
            kept.append((w, s))
            smallest[2] = s
            smallest.sort()
    return kept


def _scan(rows, work, size, parts):
    values = [w for w, s in rows]
    # The two smallest sizes in each prefix, counting duplicate jobs.
    first, second = [size + 1], [size + 1]
    for w, s in rows:
        first.append(min(first[-1], s))
        second.append(min(second[-1], max(first[-2], s)))

    for i in range(2, len(rows)):
        w, s = rows[i]
        room = work - w
        if room < values[0] + values[1]:
            break
        # Candidate triples have indices j < k < i. Then 2*w_j <= room.
        stop = bisect_right(values, room // 2, 0, i - 1)
        groups = min(parts, stop)
        for g in range(groups):
            lo = g * stop // groups
            hi = (g + 1) * stop // groups
            # j in [lo, hi) forces k < end. Relax j to the prefix [0, hi).
            end = bisect_right(values, room - values[lo], 0, i)
            if end <= lo + 1:
                continue
            # [0, hi) lies inside [0, end). Charge two distinct jobs.
            other = second[end] if first[hi] == first[end] else first[end]
            if s + first[hi] + other <= size:
                return False
    return True


def no_triple(weights: Iterable[tuple[int, int]], limits: tuple[int, int, int],
              *, parts: int = 4) -> bool:
    """Return True only when no three distinct jobs fit. False is inconclusive.

    Jobs are (work, size), limits are (work, size, count). All entries and
    parts must be positive integers, and each job must fit on its own.

    In (work, size) order discard any job with three earlier jobs no larger
    on either axis. In a feasible triple of minimum rank sum such a job
    cannot occur, since at least one of those three replacements is unused.

    On the remaining jobs fix the last job of a putative triple. Partition the
    possible ranks of its lightest companion into at most parts intervals.
    The first work in each interval bounds the work of the other companion
    from above via the remaining capacity. The resulting two nested prefixes
    contain the companions. Their least distinct size sum is attained by
    taking the smallest size in the inner prefix and the smallest remaining
    size in the outer one. If every such sum exceeds the available size,
    no triple fits. The same reasoning applies with the resources exchanged.

    With singleton intervals the test is exact. A relaxed pair then has
    actual work at most the chosen interval's work plus its complement.
    Thus parts >= m-2 suffices for exactness with m remaining jobs. For n
    jobs the worst case uses O(n) space and O(n log n + m log m * min(m,
    parts)) time when m >= 2.
    """
    if type(parts) is not int or parts <= 0:
        raise ValueError("parts must be a positive integer")
    try:
        work, size, count = limits
        rows = [(w, s) for w, s in weights]
    except (TypeError, ValueError) as exc:
        raise ValueError("expected weight pairs and a limit triple") from exc
    if any(type(x) is not int or x <= 0 for x in (work, size, count)):
        raise ValueError("limits must be positive integers")
    if any(type(w) is not int or type(s) is not int or
           not 0 < w <= work or not 0 < s <= size for w, s in rows):
        raise ValueError("jobs must be positive integer pairs within limits")
    if count < 3 or len(rows) < 3:
        return True
    if (sum(nsmallest(3, (w for w, s in rows))) > work or
            sum(nsmallest(3, (s for w, s in rows))) > size):
        return True
    kept = _frontier(rows, size)
    return (_scan(kept, work, size, parts) or
            _scan(sorted((s, w) for w, s in kept), size, work, parts))
