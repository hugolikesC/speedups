"""Maintain the first page of manual search results during rescoring."""

from heapq import heapify, heapreplace
from random import Random


_NAME = "Document archive - changing manual searches"
_REMOVED = -(10**12) - 1


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def terms():
        a = pick(12)
        b = pick(11)
        return a, b + (b >= a)

    # A manual has two title terms, an edition bonus and body hit counts.
    manuals = []
    for _ in range(4096):
        title = terms()
        bonus = pick(5)
        hits = tuple(4 + pick(8) if t in title else pick(4) for t in range(12))
        manuals.append((title, bonus, hits))

    batches = []
    previous = None
    for search in range(6):
        a, b = terms()
        while (a, b) == previous or (b, a) == previous:
            a, b = terms()
        previous = a, b

        provisional = []
        for title, bonus, _ in manuals:
            matches = (a in title) + (b in title)
            provisional.append(24 * matches + (bonus if matches else 0))
        if search == 0:
            initial = tuple(provisional)
        else:
            batches.append(tuple(enumerate(provisional)))

        # Four independent search partitions report complete scores.
        partitions = [0, 1024, 2048, 3072]
        for part in range(4):
            first = partitions.pop(pick(len(partitions)))
            changes = []
            for i in range(first, first + 1024):
                hits = manuals[i][2]
                changes.append((i, provisional[i] + hits[a] + hits[b]))
            batches.append(tuple(changes))
            if part == 1:
                batches.append(())  # Page refresh while later partitions are pending.
    return {_NAME: (initial, 20, tuple(batches))}


def _block_page(scores, heads, k):
    # Only changed blocks need a fresh head. Ties favor earlier blocks.
    for j, head in enumerate(heads):
        if head is None:
            base = j * 64
            heads[j] = (-max(scores[base:base + 64]), base, None)
    heap = heads.copy()
    heapify(heap)
    page = []
    for remaining in range(k - 1, -1, -1):
        negated, base, block = heap[0]
        if block is None:
            block = scores[base:base + 64]
        offset = block.index(-negated)
        page.append(base + offset)
        if remaining:
            block[offset] = _REMOVED
            heapreplace(heap, (-max(block), base, block))
    return tuple(page)


class _Search:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.heads = None
        self.page = None

    def apply(self, batch):
        if not batch and self.page is not None:
            return self.page
        scores = self.scores
        n, k = len(scores), self.k
        if self.heads is None or len(batch) == n:
            for i, score in batch:
                scores[i] = score
            self.heads = None
        else:
            heads = self.heads
            for i, score in batch:
                scores[i] = score
                heads[i >> 6] = None

        if k == 1:
            self.page = (scores.index(max(scores)),)
        elif 8 * k >= n:
            order = sorted(range(n), key=scores.__getitem__, reverse=True)
            self.page = tuple(order[:k])
        else:
            if self.heads is None:
                self.heads = [None] * ((n + 63) // 64)
            self.page = _block_page(scores, self.heads, k)
        return self.page


def special(initial, k):
    return _Search(initial, k)
