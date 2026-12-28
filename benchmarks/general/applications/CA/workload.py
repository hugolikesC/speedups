"""An ordered triage board for a fixed pool of open support tickets."""

from bisect import bisect_left, insort
from operator import itemgetter
from random import Random


LABEL = "Customer support tickets during a queue handover"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    n = 2800 + pick(801)
    tiers = (0, 0, 0, 0, 1, 1, 1, 2, 2, 3)
    level = [tiers[pick(len(tiers))] for _ in range(n)]
    # None means waiting on the customer. Other values start the current wait.
    since = [-pick(720) if pick(5) else None for _ in range(n)]

    def scores(minute):
        return tuple(-1 if start is None else
                     16 * level[i] + min(48, (minute - start) // 15)
                     for i, start in enumerate(since))

    initial = previous = scores(0)
    batches = []
    for minute in range(1, 49):
        review = minute % 12 == 0
        for _ in range(12 + pick(17) + (80 if review else 0)):
            i = pick(n)
            action = pick(10)
            if since[i] is None:
                since[i] = minute
            elif action < 4:
                since[i] = None
            elif action < 7:
                level[i] = min(3, level[i] + 1)
            elif action == 7:
                level[i] = max(0, level[i] - 1)
            else:
                since[i] = minute
        # Publish the final replacement per ticket, coalescing same-minute edits.
        current = scores(minute)
        batches.append(tuple((i, value) for i, value in enumerate(current)
                             if value != previous[i]))
        previous = current
        if review:
            batches.append(())  # A second board refresh with no intervening work.
    return {LABEL: (initial, 50, tuple(batches))}


class _Board:
    """Keep an ordered reserve beyond the visible tickets."""

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.limit = min(len(initial), 2 * k)
        self._rebuild()

    def _rebuild(self):
        scores = self.scores
        # Stable sorting of ascending IDs handles tied scores.
        ids = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        self.front = [(-scores[i], i) for i in ids[:self.limit]]
        self.cut = self.front[-1]
        self.answer = tuple(ids[:self.k])

    def apply(self, batch):
        if not batch:
            return self.answer
        scores = self.scores
        if len(batch) * 4 >= len(scores):
            # Avoid repeated list shifts for bulk reprioritization.
            for i, value in batch:
                scores[i] = value
            self._rebuild()
            return self.answer

        front, cut = self.front, self.cut
        floor = -cut[0]
        visible = front[self.k - 1]
        dirty = False
        # Use a fixed admission boundary throughout the batch. It can
        # remain valid even after the ticket that defined it has moved.
        for i, value in batch:
            old = scores[i]
            scores[i] = value
            if (old < floor and value < floor) or old == value:
                continue
            before, after = (-old, i), (-value, i)
            if before <= cut:
                front.pop(bisect_left(front, before))
            if after <= cut:
                insort(front, after)
            if before <= visible or after <= visible:
                dirty = True

        if len(front) < self.k:
            self._rebuild()
        else:
            if len(front) > self.limit:
                del front[self.limit:]
                self.cut = front[-1]
            if dirty:
                self.answer = tuple(map(itemgetter(1), front[:self.k]))
        return self.answer


def special(initial, k):
    return _Board(initial, k)
