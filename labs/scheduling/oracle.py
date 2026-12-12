"""Count bins for offline packing of indivisible (work, size) jobs.

Each bin has limits (work, size, count). All entries are positive Python
integers. Empty input needs zero bins. Invalid inputs and jobs that cannot
fit alone raise ValueError. The lower bound works on large inputs. Exact
search is exponential and restricted to MAX_EXACT_JOBS jobs.
"""

from bisect import bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import accumulate
from typing import Iterable

MAX_EXACT_JOBS = 18
_Weight = tuple[int, int]
_Limits = tuple[int, int, int]


def _positive_row(row, width, label):
    try:
        values = tuple(row)
    except TypeError as exc:
        raise ValueError(f"{label} must contain {width} positive integers") from exc
    if len(values) != width or any(type(x) is not int or x <= 0 for x in values):
        raise ValueError(f"{label} must contain {width} positive integers")
    return values


def _read(weights, limits, *, exact=False):
    work, size, count = _positive_row(limits, 3, "limits")
    try:
        rows = iter(weights)
    except TypeError as exc:
        raise ValueError("weights must be an iterable of pairs") from exc
    jobs = Counter()
    for i, row in enumerate(rows):
        if exact and i >= MAX_EXACT_JOBS:
            raise ValueError(f"exact search supports at most {MAX_EXACT_JOBS} jobs")
        w, s = _positive_row(row, 2, f"job {i}")
        if w > work or s > size:
            raise ValueError(f"job {i} exceeds bin limits")
        jobs[w, s] += 1
    return jobs, (work, size, count)


def _ceil(x, d):
    return (x + d - 1) // d


def _projection(values, capacity):
    """One-dimensional bounds, given (weight, multiplicity) pairs.

    For each k, round (k+1)*weight/capacity strictly down. The sum of
    these integers in any nonempty feasible bin is strictly below k+1.
    """
    bound = _ceil(sum(x * n for x, n in values), capacity)
    for k in range(1, 9):
        total = sum((((k + 1) * x - 1) // capacity) * n for x, n in values)
        bound = max(bound, _ceil(total, k))
    return bound


def _cliques(jobs, limits, axis):
    """Sweep mixed sets of pairwise incompatible jobs.

    Write P,Q for the two capacities in the chosen order. At each integer
    r from 0 to ceil(P/2), take all jobs with p > P-r and all jobs with
    p >= r and 2q > Q. Any two in the first group, or one in each, exceed
    P together. Two in the second group exceed Q. Each selected job thus
    requires its own bin and any unavoidable empty slots add across them.
    """
    primary, secondary = limits[axis], limits[1 - axis]
    min_p = min(job[axis] for job in jobs)
    min_q = min(job[1 - axis] for job in jobs)
    slots = min(limits[2], primary // min_p, secondary // min_q)
    last = _ceil(primary, 2)
    events = defaultdict(lambda: [0, 0])
    selected = lost = 0
    for job, n in jobs.items():
        p, q = job[axis], job[1 - axis]
        companions = min(slots - 1, (primary - p) // min_p, (secondary - q) // min_q)
        waste = slots - 1 - companions
        if 2 * q > secondary:
            # Already selected at 0, stays selected precisely while r <= p.
            selected += n
            lost += n * waste
            change, delta = p + 1, -n
        else:
            change, delta = primary - p + 1, n
        if change <= last:
            events[change][0] += delta
            events[change][1] += delta * waste

    total = sum(jobs.values())
    bound = max(selected, _ceil(total + lost, slots))
    # Apply ties together. An intermediate group may contain compatible jobs.
    for r in sorted(events):
        selected += events[r][0]
        lost += events[r][1]
        bound = max(bound, selected, _ceil(total + lost, slots))
    return bound


def _bound(jobs, limits):
    if not jobs:
        return 0
    work, size, count = limits
    n = sum(jobs.values())
    if count == 1:
        return n
    return max(
        _ceil(n, count),
        _projection([(w, m) for (w, s), m in jobs.items()], work),
        _projection([(s, m) for (w, s), m in jobs.items()], size),
        _cliques(jobs, limits, 0),
        _cliques(jobs, limits, 1),
    )


def lower_bound(weights: Iterable[_Weight], limits: _Limits) -> int:
    """Return a certified lower bound, possibly strictly below the optimum.

    For n jobs of d distinct weights this uses O(n + d log d) time and
    O(d) space, counting operations on integers at unit cost.
    """
    return _bound(*_read(weights, limits))


def _feasible(ordered, limits, bins):
    # In each suffix, any j jobs cost at least the sum of its j smallest
    # work values and at least the sum of its j smallest sizes.
    suffixes = [
        (list(accumulate(sorted(w for w, s in ordered[i:]))),
         list(accumulate(sorted(s for w, s in ordered[i:]))))
        for i in range(len(ordered))
    ]

    @lru_cache(maxsize=8192)
    def place(i, free):
        if i == len(ordered):
            return True
        works, sizes = suffixes[i]
        available = sum(min(c, bisect_right(works, w), bisect_right(sizes, s))
                        for w, s, c in free)
        if available < len(ordered) - i:
            return False
        w, s = ordered[i]
        for j, (a, b, c) in enumerate(free):
            if a < w or b < s or (j and free[j - 1] == free[j]):
                continue
            # Bins with the same residual triple are interchangeable.
            remaining = free[:j] + free[j + 1:]
            if c > 1 and a > w and b > s:
                remaining = tuple(sorted((*remaining, (a - w, b - s, c - 1))))
            if place(i + 1, remaining):
                return True
        return False

    result = place(0, (limits,) * bins)
    place.cache_clear()
    return result


def optimal_count(weights: Iterable[_Weight], limits: _Limits) -> int:
    """Return the minimum bin count. Raise ValueError above MAX_EXACT_JOBS.

    First fit supplies a feasible upper bound. For every smaller candidate
    starting at the lower bound, search all placements up to bin symmetry,
    pruning only when residual capacity cannot hold the remaining jobs.
    """
    jobs, limits = _read(weights, limits, exact=True)
    work, size, count = limits

    def priority(job):
        w, s = job
        return max(w * size, s * work), w * size + s * work, w

    ordered = sorted(jobs.elements(), key=priority, reverse=True)
    free = []
    for w, s in ordered:
        for i, (a, b, c) in enumerate(free):
            if c and a >= w and b >= s:
                free[i] = (a - w, b - s, c - 1)
                break
        else:
            free.append((work - w, size - s, count - 1))
    for bins in range(_bound(jobs, limits), len(free)):
        if _feasible(ordered, limits, bins):
            return bins
    return len(free)
