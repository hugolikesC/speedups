"""First-page polling for a shared customer support queue."""

from bisect import bisect_left, insort_left
from heapq import nlargest
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Higher tiers come first. Within a tier, an earlier deadline wins.
    # Deadlines are absolute minutes from the beginning of the observation.
    inactive = -1_000_000
    scores = []
    for _ in range(2400):
        status = pick(100)
        if status < 15:
            scores.append(inactive)
        elif status == 15:
            scores.append(20_000 - pick(61))
        elif status < 32:
            scores.append(10_000 - pick(241))
        else:
            scores.append(-pick(721))

    initial = tuple(scores)
    batches = []
    for poll in range(1, 61):
        # The dashboard polls every ten seconds. The change feed publishes
        # every thirty seconds, including notes that leave priority unchanged.
        if poll % 3:
            batches.append(())
            continue
        minute = poll // 6
        touched = set()
        updates = []
        for _ in range(3 + pick(6)):
            ticket = pick(len(scores))
            while ticket in touched:
                ticket = pick(len(scores))
            touched.add(ticket)
            action = pick(12)
            if action < 6:
                score = scores[ticket]
            elif action < 9:
                score = inactive
            elif action < 11:
                score = 10_000 - (minute + 30 + pick(91))
            else:
                score = 20_000 - (minute + 5 + pick(11))
            scores[ticket] = score
            updates.append((ticket, score))
        batches.append(tuple(updates))
    return {"Customer support queue polling": (initial, 12, tuple(batches))}


class _Queue:
    __slots__ = ("scores", "k", "capacity", "pool", "cut", "reply")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.capacity = min(len(initial), k + 8)
        self.reply = None

    def _build(self):
        scores = self.scores
        n = len(scores)
        cap = self.capacity
        # Both selections preserve the ascending ID order of equal scores.
        if cap * 8 < n:
            best = nlargest(cap, range(n), key=scores.__getitem__)
        else:
            best = sorted(range(n), key=scores.__getitem__, reverse=True)[:cap]
        self.pool = [(-scores[i], i) for i in best]
        self.cut = self.pool[-1] if cap < n else (10**12, n)
        self.reply = tuple(best[:self.k])
        return self.reply

    def apply(self, batch):
        if self.reply is None:
            for i, new in batch:
                self.scores[i] = new
            return self._build()
        if not batch:
            return self.reply

        # The pool contains exactly the keys <= cut. The cut stays fixed
        # through a whole batch, even when the ticket that set it moves.
        scores = self.scores
        cut = self.cut
        floor = -cut[0]
        changes = []
        for i, new in batch:
            old = scores[i]
            if old != new:
                scores[i] = new
                if old >= floor or new >= floor:
                    changes.append((i, old, new))
        m = len(changes)
        if not m:
            return self.reply

        pool = self.pool
        if m * (len(pool) + m) > 4 * len(scores):
            return self._build()
        last = pool[self.k - 1]
        visible = False
        for i, old, new in changes:
            before, after = (-old, i), (-new, i)
            if before <= last or after <= last:
                visible = True
            if before <= cut:
                del pool[bisect_left(pool, before)]
            if after <= cut:
                insort_left(pool, after)

        if len(pool) < self.k:
            return self._build()
        if len(pool) > self.capacity:
            del pool[self.capacity:]
            self.cut = pool[-1]
        if visible:
            self.reply = tuple(i for _, i in pool[:self.k])
        return self.reply


def special(initial, k):
    return _Queue(initial, k)
