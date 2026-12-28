"""A factory dispatch board reporting the next work orders at every poll."""

from heapq import nlargest
from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Orders are issued in lots of 32. Deadlines are quarter-hour slots
    # measured from the same shift boundary throughout the session.
    lots = 64 + draw(32)
    size = 32 * lots
    due = [draw(193) - 16 for _ in range(size)]
    credit = [32 if draw(12) == 0 else 0 for _ in range(size)]
    penalty = [512 if draw(5) == 0 else 0 for _ in range(size)]

    def score(i):
        return credit[i] - due[i] - penalty[i]

    initial = tuple(score(i) for i in range(size))
    polls = []
    last_message = ()
    for poll in range(60):
        phase = poll % 15
        if phase == 0:
            message = ()
        elif phase == 4:
            # A supervisor expedites an order. The machine later starts it.
            rush = draw(size)
            while penalty[rush] == 1024:
                rush = (rush + 1) % size
            penalty[rush] = 0
            credit[rush] = 96
            due[rush] = -draw(8)
            message = ((rush, score(rush)),)
        elif phase == 9:
            penalty[rush] = 1024
            message = ((rush, score(rush)),)
        elif phase == 12:
            # Material clearance republishes the entire lot, including
            # orders that were already ready for dispatch.
            start = 32 * draw(lots)
            for i in range(start, start + 32):
                if penalty[i] == 512:
                    penalty[i] = 0
            message = tuple((i, score(i)) for i in range(start, start + 32))
        else:
            activity = draw(16)
            if activity < 11:
                message = ()
            elif activity < 14:
                message = last_message
            else:
                i = draw(size)
                due[i] += (1 + draw(8)) * (-1 if draw(2) else 1)
                message = ((i, score(i)),)
        if message:
            last_message = message
        polls.append(message)
    return {"Factory work order dispatch board": (initial, 16, tuple(polls))}


class _Board:
    __slots__ = ("scores", "k", "capacity", "pool", "cut", "reply")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.capacity = min(len(initial), k + 8)
        self._refill()

    def _refill(self):
        scores = self.scores
        ids = range(len(scores))
        # Stable selection from increasing IDs settles equal scores.
        if 8 * self.capacity < len(scores):
            ids = nlargest(self.capacity, ids, key=scores.__getitem__)
        else:
            ids = sorted(ids, key=scores.__getitem__, reverse=True)[:self.capacity]
        self.pool = {(-scores[i], i) for i in ids}
        self.cut = (-scores[ids[-1]], ids[-1])
        self.reply = tuple(ids[:self.k])

    def apply(self, batch):
        if not batch:
            return self.reply

        scores, pool, cut = self.scores, self.pool, self.cut
        floor = -cut[0]
        changed = False
        for i, value in batch:
            old = scores[i]
            if old == value:
                continue
            scores[i] = value
            if old < floor and value < floor:
                continue
            before, after = (-old, i), (-value, i)
            if before <= cut:
                pool.remove(before)
                changed = True
            if after <= cut:
                pool.add(after)
                changed = True

        # The pool now contains exactly the ranks at or above the old
        # cutoff. Tighten only after the entire poll is committed.
        if changed:
            if len(pool) < self.k:
                self._refill()
            else:
                ordered = sorted(pool)
                if len(ordered) > self.capacity:
                    del ordered[self.capacity:]
                    self.pool = set(ordered)
                    self.cut = ordered[-1]
                self.reply = tuple(i for _, i in ordered[:self.k])
        return self.reply


def special(initial, k):
    return _Board(initial, k)
