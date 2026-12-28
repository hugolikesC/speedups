"""Rank open component replenishment orders for a factory dispatch board."""

from bisect import bisect_left, insort_left
from itertools import compress
from operator import itemgetter
from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    n = 4096
    pool = list(range(n))
    popular = tuple(pool.pop(pick(len(pool))) for _ in range(12))
    weight = tuple((1, 1, 1, 2, 2, 3, 4)[pick(7)] for _ in range(n))
    open_lots = [1 + pick(80) if pick(4) == 0 else 0 for _ in range(n)]
    initial = tuple(q * w for q, w in zip(open_lots, weight))

    batches = []
    for _ in range(48):
        # A poll reports the final score of each order touched since the last poll.
        updates = {}
        count = 0 if pick(16) == 0 else 24 + pick(41)
        for _ in range(count):
            order = popular[pick(len(popular))] if pick(2) else pick(n)
            q = open_lots[order]
            if q and pick(5) < 2:
                q = max(0, q - 1 - pick(40))
            else:
                q += 1 + pick(24)
            open_lots[order] = q
            updates[order] = q * weight[order]
        batches.append(tuple(updates.items()))
    return {"Component replenishment dispatch board": (initial, 24, tuple(batches))}


class _Dispatch:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.reserve = min(len(initial), k + max(k, 16))
        self._rebuild()

    def _rebuild(self):
        scores = self.scores
        ids = range(len(scores))
        # Dormant orders score zero. Omit them only if the reserve fills
        # with positive scores. Stable sorting retains increasing ID on ties.
        pool = sorted(compress(ids, scores), key=scores.__getitem__, reverse=True)
        if len(pool) < len(scores) and (
                len(pool) < self.reserve or scores[pool[self.reserve - 1]] < 0):
            pool = sorted(ids, key=scores.__getitem__, reverse=True)
        self.front = [(-scores[i], i) for i in pool[:self.reserve]]
        self.cut = self.front[-1]
        self.answer = tuple(pool[:self.k])

    def apply(self, batch):
        if not batch:
            return self.answer
        scores, front = self.scores, self.front
        # Bound the possible shifts, including growth during this batch.
        if len(batch) * (len(front) + len(batch)) > 8 * len(scores):
            for i, score in batch:
                scores[i] = score
            self._rebuild()
            return self.answer

        # The cut stays fixed through this batch, even if its own order moves.
        cut = self.cut
        floor = -cut[0]
        kth = -front[self.k - 1][0]
        dirty = False
        for i, score in batch:
            old = scores[i]
            if score == old:
                continue
            scores[i] = score
            if old < floor and score < floor:
                continue
            if old >= kth or score >= kth:
                dirty = True
            if old >= floor:
                before = (-old, i)
                if before <= cut:
                    del front[bisect_left(front, before)]
            if score >= floor:
                after = (-score, i)
                if after <= cut:
                    insort_left(front, after)

        if len(front) < self.k:
            self._rebuild()
        else:
            if len(front) > 2 * self.reserve:
                del front[self.reserve:]
                self.cut = front[-1]
            if dirty:
                self.answer = tuple(map(itemgetter(1), front[:self.k]))
        return self.answer


def special(initial, k):
    return _Dispatch(initial, k)
