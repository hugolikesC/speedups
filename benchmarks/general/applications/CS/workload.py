"""An online priority board for routine lighting maintenance."""

from heapq import nlargest
from random import Random


def cases(seed):
    random_value = Random(seed).random

    def pick(limit):
        return int(random_value() * limit)

    def choose(ids, count):
        # Select distinct zones on the current route without ranking them.
        for _ in range(min(count, len(ids))):
            i = pick(len(ids))
            ids[i], ids[-1] = ids[-1], ids[i]
            yield ids.pop()

    floor = 24
    building = 8 * floor
    n = 12 * building
    hours = [pick(2041) for _ in range(n)]
    flagged = [pick(100) == 0 for _ in range(n)]

    def priority(i):
        return hours[i] - 2000 + (3000 if flagged[i] else 0)

    def readings(start):
        # Six buildings upload the previous day's meter changes together.
        updates = []
        for first in range(start, start + n // 2, floor):
            common = 4 + pick(9)
            for i in range(first, first + floor):
                hours[i] += common + pick(4)
                updates.append((i, priority(i)))
        return tuple(updates)

    def reports():
        start = pick(12) * building
        candidates = [i for i in range(start, start + building) if not flagged[i]]
        updates = []
        for i in choose(candidates, 1 + pick(4)):
            flagged[i] = True
            updates.append((i, priority(i)))
        return tuple(updates)

    def completions(district):
        start = district * (n // 3)
        due = [i for i in range(start, start + n // 3) if flagged[i] or hours[i] >= 2000]
        updates = []
        for i in choose(due, 4 + pick(5)):
            hours[i] = 0
            flagged[i] = False
            updates.append((i, priority(i)))
        return tuple(updates)

    initial = tuple(priority(i) for i in range(n))
    batches = []
    for _ in range(4):
        batches.extend((readings(0), readings(n // 2), ()))
        for district in range(3):
            batches.append(reports())
            batches.append(completions(district))
            if district == 1:
                batches.append(())
        batches.extend((reports(), ()))
    return {"Office lighting maintenance board": (initial, 24, tuple(batches))}


class _Board:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.answer = None

    def _select(self):
        scores, k = self.scores, self.k
        # Input order breaks ties in favor of smaller IDs.
        chosen = nlargest(2 * k, range(len(scores)), key=scores.__getitem__)
        self.last = chosen[-1]
        self.floor = scores[self.last]
        self.pool = {i: (-scores[i], i) for i in chosen}
        self.answer = tuple(chosen[:k])
        return self.answer

    def apply(self, batch):
        if not batch and self.answer is not None:
            return self.answer
        scores, k = self.scores, self.k
        if self.answer is None or 2 * k >= len(scores):
            for i, value in batch:
                scores[i] = value
            if 2 * k < len(scores):
                return self._select()
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            self.answer = tuple(order[:k])
            return self.answer

        # The inclusive cutoff stays fixed until reselection or trimming.
        floor, last, pool = self.floor, self.last, self.pool
        changed = False
        for i, value in batch:
            old = scores[i]
            if old == value:
                continue
            scores[i] = value
            if old < floor and value < floor:
                continue
            if value > floor or (value == floor and i <= last):
                pool[i] = (-value, i)
                changed = True
            elif i in pool:
                del pool[i]
                changed = True

        if not changed:
            return self.answer
        if len(pool) < k:
            return self._select()

        order = sorted(pool.values())
        if len(order) > 2 * k:
            for _, i in order[2 * k:]:
                del pool[i]
            negative, self.last = order[2 * k - 1]
            self.floor = -negative
        self.answer = tuple(i for _, i in order[:k])
        return self.answer


def special(initial, k):
    return _Board(initial, k)
