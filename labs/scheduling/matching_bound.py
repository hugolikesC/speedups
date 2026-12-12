"""Optional certified lower bounds from exact two-job packings."""

from typing import Iterable

if __package__:
    from . import oracle, packing
    from .triples import no_triple
else:
    import oracle
    import packing
    from triples import no_triple


def _pair_count(jobs, caps):
    """Minimum number of bins when count is capped at two.

    The sweep is first fit by descending maximum normalized weight.
    Its first job X gets the earliest compatible Y, and deleting both
    leaves the same rule. Normalize both capacities to one, swapping
    axes so X.work is the largest coordinate. In a maximum matching
    containing X-Z and Y-P, replace them by X-Y and Z-P. Work fits
    since P.work <= X.work. If Y is size-dominant, Z.size <= Y.size
    by order. Otherwise Z.size <= Y.work <= 1-X.work and P.size <=
    X.work. Either way size fits too. A single displaced pair can be
    replaced directly. An unpairable X is necessarily alone. Induct.
    """
    pair_caps = packing.Caps(caps.work, caps.size, min(caps.count, 2))
    return len(packing.pack(jobs, pair_caps, method="sweep"))


def _subsets(jobs, work, size):
    """Generate subsets with at most two members in any feasible bin."""
    low_w = min(j.work for j in jobs)
    low_s = min(j.size for j in jobs)
    # Of any three selected jobs, two would be heavy along the same axis.
    yield [j for j in jobs if 2*j.work + low_w > work or 2*j.size + low_s > size]

    # Include all jobs above one third of the projected capacity and
    # extend the prefix while even its three lightest jobs cannot fit.
    for a, b in ((size, work), (1, 0), (0, 1)):
        limit = a*work + b*size
        ranked = sorted(jobs, key=lambda j: (a*j.work + b*j.size, j.work, j.size),
                        reverse=True)
        scores = [a*j.work + b*j.size for j in ranked]
        end = 2
        while end < len(jobs) and scores[end-2] + scores[end-1] + scores[end] > limit:
            end += 1
        yield ranked[:end]


def _lane(jobs, caps):
    n = len(jobs)
    limits = caps.work, caps.size, caps.count
    if caps.count <= 2 or n <= 2:
        return _pair_count(jobs, caps)
    # Every group of up to width jobs fits, attaining the count bound.
    width = min(caps.count, n)
    if all(width*j.work <= caps.work and width*j.size <= caps.size for j in jobs):
        return (n + width - 1) // width
    rows = [(j.work, j.size) for j in jobs]
    best = oracle.lower_bound(rows, limits)
    if best == n:
        return n
    paired = _pair_count(jobs, caps)
    # Pair within each bin. A packing in b bins yields at least (n-b)/2
    # disjoint pairs, at most n-paired. Thus b >= 2*paired-n.
    best = max(best, 2*paired - n)
    if best == paired or no_triple(rows, limits):
        return paired

    # These jobs cannot occur in any feasible triple, even with the
    # lightest possible companions. They can augment every tested subset.
    low_w, low_s = min(w for w, s in rows), min(s for w, s in rows)
    fixed, rest = [], []
    for j in jobs:
        if j.work + 2*low_w > caps.work or j.size + 2*low_s > caps.size:
            fixed.append(j)
        else:
            rest.append(j)
    if len(rest) <= 2:
        return paired

    seen = []
    for subset in _subsets(rest, caps.work, caps.size):
        if len(fixed) + len(subset) <= best:
            continue
        if len(fixed) + len(subset) == n:
            return paired
        ids = frozenset(j.id for j in subset)
        if any(ids <= previous for previous in seen):
            continue
        seen.append(ids)
        best = max(best, _pair_count(fixed + subset, caps))
        if best == paired:
            break
    return best


def lower_bound(jobs: Iterable[packing.Item], caps: packing.Caps) -> int:
    """Sum independent lane bounds in O(n log n) time and O(n) space.

    Restrict any valid packing to a subset with no feasible triple.
    Each surviving bin then holds at most two jobs, so the minimum
    two-job bin count on the subset lower-bounds the original count.
    A constant number of subsets augments the basic oracle bounds.
    """
    return sum(_lane(group, caps) for group in packing._group(jobs, caps).values())
