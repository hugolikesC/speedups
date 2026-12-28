"""Live preparation priorities for a regional equipment rental desk."""

from heapq import nlargest
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # All times are working minutes relative to one fixed planning origin.
    n = 3000
    depot = [pick(4) for _ in range(n)]
    pickup = [30 + 15 * pick(128) for _ in range(n)]
    prep = [10 + 5 * pick(15) for _ in range(n)]
    delay = [5 * pick(7) for _ in range(4)]

    def priority(i):
        return prep[i] + delay[depot[i]] - pickup[i]

    initial = tuple(priority(i) for i in range(n))
    refreshes = (10 + pick(8), 32 + pick(8))
    batches = []
    for poll in range(48):
        if poll in refreshes:
            site = pick(4)
            delay[site] = (delay[site] + 5 * (1 + pick(6))) % 35
            updates = tuple((i, priority(i)) for i in range(n) if depot[i] == site)
        else:
            # A portion of amendments concern pickups in the next half shift.
            soon = [i for i in range(n) if pickup[i] <= 240]
            changed = []
            for _ in range(pick(8)):
                i = soon[pick(len(soon))] if soon and pick(2) else pick(n)
                if i in changed:
                    continue
                changed.append(i)
                if pick(3):
                    adjustment = 15 * (1 + pick(4))
                    if pick(2) and pickup[i] >= adjustment:
                        adjustment = -adjustment
                    pickup[i] += adjustment
                else:
                    prep[i] = 10 + 5 * pick(15)
            updates = tuple((i, priority(i)) for i in changed)
        batches.append(updates)
    return {'Rental reservations to prepare next': (initial, 24, tuple(batches))}


class _PreparationBoard:
    """Keep every ID meeting a score and tie-break cutoff, with a reserve."""

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.capacity = min(len(initial), k + max(k, 8))
        self.reply = None

    def _refill(self):
        scores = self.scores
        ids = range(len(scores))
        # Input order is the tie-break for both stable selections.
        if self.capacity * 8 < len(scores):
            order = nlargest(self.capacity, ids, key=scores.__getitem__)
        else:
            order = sorted(ids, key=scores.__getitem__, reverse=True)[:self.capacity]
        self._keep(order)
        self.reply = tuple(order[:self.k])
        return self.reply

    def _keep(self, order):
        self.pool = set(order)
        self.last = order[-1]
        self.floor = self.scores[self.last]

    def apply(self, batch):
        scores = self.scores
        if self.reply is None:
            for i, new in batch:
                scores[i] = new
            return self._refill()
        if not batch:
            return self.reply

        pool, floor, last = self.pool, self.floor, self.last
        boundary = scores[self.reply[-1]]
        rerank = False
        for i, new in batch:
            old = scores[i]
            if new == old:
                continue
            scores[i] = new
            if old < floor and new < floor:
                continue
            if new > floor or (new == floor and i <= last):
                pool.add(i)
            else:
                pool.discard(i)
            if old >= boundary or new >= boundary:
                rerank = True

        if len(pool) < self.k:
            return self._refill()
        if not rerank and len(pool) <= self.capacity:
            return self.reply
        order = sorted(pool, key=lambda i: (-scores[i], i))
        if len(order) > self.capacity:
            self._keep(order[:self.capacity])
        self.reply = tuple(order[:self.k])
        return self.reply


def special(initial, k):
    return _PreparationBoard(initial, k)
