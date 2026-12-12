"""Minimum-bin pairing for two constrained resources.

For any jobs, pairs() solves the problem with at most two items per
batch. solve() handles the original count cap when a simple certificate
also applies. A None result means the certificate did not apply.
"""
from __future__ import annotations

from bisect import bisect_right
from heapq import nsmallest
from typing import Iterable

if __package__:
    from .packing import Caps, Item, _group
    from .triples import no_triple
else:
    from packing import Caps, Item, _group
    from triples import no_triple


class _Partners:
    """Jobs in increasing size order, with subtree minima of remaining work."""
    __slots__ = ("base", "sizes", "tree", "absent")

    def __init__(self, jobs, max_work):
        n = len(jobs)
        self.absent = max_work + 1
        self.sizes = [job.size for job in jobs]
        base = self.base = 1 << (n - 1).bit_length()
        tree = self.tree = [self.absent] * (2 * base)
        tree[base:base+n] = [job.work for job in jobs]
        for i in range(base - 1, 0, -1):
            tree[i] = min(tree[2*i], tree[2*i + 1])

    def delete(self, i):
        """Return False for a previous partner. Otherwise remove this job."""
        p = self.base + i
        tree = self.tree
        if tree[p] == self.absent:
            return False
        value = self.absent
        while tree[p] != value:
            tree[p] = value
            if p == 1:
                break
            value = min(value, tree[p ^ 1])
            p >>= 1
        return True

    def last_fit(self, work, size):
        """Rightmost active index with size ≤ size and work ≤ work."""
        tree, base = self.tree, self.base
        if tree[1] > work:
            return -1
        stop = bisect_right(self.sizes, size)
        if stop == len(self.sizes):
            p = 1
        else:
            # Decompose the prefix into right-to-left subtrees. The
            # first with sufficiently small minimum holds our partner.
            p = base + stop
            while p > 1:
                if p & 1 and tree[p-1] <= work:
                    p -= 1
                    break
                p >>= 1
            else:
                return -1
        while p < base:
            p = 2*p + 1
            if tree[p] > work:
                p -= 1
        return p - base


def _pairs(group, caps):
    if caps.count == 1 or len(group) < 2:
        return [[job] for job in group]
    jobs = sorted(group, key=lambda j: j.size)
    partners = _Partners(jobs, caps.work)
    result = []
    for i in sorted(range(len(jobs)), key=lambda i: jobs[i].work, reverse=True):
        if not partners.delete(i):
            continue
        x = jobs[i]
        k = partners.last_fit(caps.work - x.work, caps.size - x.size)
        if k < 0:
            result.append([x])
        else:
            partners.delete(k)
            result.append([x, jobs[k]])
    return result


def pairs(jobs: Iterable[Item], caps: Caps) -> list[list[Item]]:
    """Optimal batches for the same work and size limits, count capped at two.

    Take a remaining job X of greatest work and its feasible partner Y
    of greatest size. In a maximum matching with edges X-Z and Y-P,
    replace them by X-Y and Z-P. P uses no more work than X and Z no
    more size than Y, so Z-P fits. A single displaced edge needs just
    one substitution. If neither was matched, the matching was not
    maximum. An unpairable X is forced to be single. Induct on the
    remaining jobs. The argument works with ties and unequal limits.
    """
    return [batch for group in _group(jobs, caps).values() for batch in _pairs(group, caps)]


def _pair_only(group, caps):
    if caps.count <= 2 or len(group) < 3:
        return True
    w, s = caps.work, caps.size
    # Three jobs heavy in at least one dimension would overload one axis.
    if all(2*j.work > w or 2*j.size > s for j in group):
        return True
    # Every feasible triple satisfies each projected capacity.
    return (sum(nsmallest(3, (j.work for j in group))) > w or
            sum(nsmallest(3, (j.size for j in group))) > s or
            sum(nsmallest(3, (j.work*s + j.size*w for j in group))) > 2*w*s or
            no_triple(((j.work, j.size) for j in group), (w, s, caps.count)))


def solve(jobs: Iterable[Item], caps: Caps) -> list[list[Item]] | None:
    """Return a proven minimum packing when a pair-only test succeeds."""
    groups = _group(jobs, caps)
    if not all(_pair_only(group, caps) for group in groups.values()):
        return None
    return [batch for group in groups.values() for batch in _pairs(group, caps)]
