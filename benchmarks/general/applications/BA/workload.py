"""Rank cosmetic finish maintenance across a portfolio of office buildings."""

from random import Random


_NAME = "Daily floor finish maintenance board"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    buildings, floors, zones = 16, 8, 20
    n = buildings * floors * zones
    exposure = tuple(1 + pick(4) for _ in range(n))
    wear = [pick(91) for _ in range(n)]
    initial = tuple(wear[i] * exposure[i] for i in range(n))
    first_floor = tuple(pick(floors) for _ in range(buildings))
    batches = []

    def inspect(ids, low, high):
        changes = []
        for i in ids:
            wear[i] = min(100, max(0, wear[i] + low + pick(high - low + 1)))
            changes.append((i, wear[i] * exposure[i]))
        return tuple(changes)

    for day in range(5):
        # Each building's crew surveys one floor and schedules two touch-ups.
        round_ids = []
        for b in range(buildings):
            floor = (first_floor[b] + day) % floors
            start = (b * floors + floor) * zones
            round_ids.extend(range(start, start + zones))
        batches.append(inspect(round_ids, -4, 12))
        repairs = set()
        for start in range(0, len(round_ids), zones):
            local = round_ids[start:start + zones]
            repairs.update(sorted(local, key=wear.__getitem__, reverse=True)[:2])

        # The dashboard also refreshes when there are no spot reports.
        for poll in range(6):
            count = 0 if poll == 2 else pick(6)
            ids = []
            while len(ids) < count:
                i = pick(n)
                if i not in ids:
                    ids.append(i)
            batches.append(inspect(ids, 1, 9))

        # Record the closing survey and the condition after completed work.
        close = []
        for i in round_ids:
            if i in repairs:
                wear[i] = pick(9)
            else:
                wear[i] = min(100, wear[i] + pick(5))
            close.append((i, wear[i] * exposure[i]))
        batches.append(tuple(close))

    return {_NAME: (initial, 24, tuple(batches))}


class _Board:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.limit = min(2 * k, len(initial))
        self.answer = None

    def _rank(self, ascending_ids):
        scores = self.scores
        order = sorted(ascending_ids, key=scores.__getitem__, reverse=True)
        if len(order) >= self.limit:
            # All untracked IDs rank below this fixed score and ID boundary.
            self.tracked = set(order[:self.limit])
            self.last_id = order[self.limit - 1]
            self.floor = scores[self.last_id]
        self.answer = tuple(order[:self.k])
        self.kth_score = scores[self.answer[-1]]
        return self.answer

    def apply(self, batch):
        scores = self.scores
        if self.answer is None:
            for i, value in batch:
                scores[i] = value
            return self._rank(range(len(scores)))
        if not batch:
            return self.answer

        tracked = self.tracked
        floor, last_id, kth = self.floor, self.last_id, self.kth_score
        dirty = False
        for i, value in batch:
            old = scores[i]
            if old == value:
                continue
            scores[i] = value
            if old < floor and value < floor:
                continue
            if value > floor or (value == floor and i <= last_id):
                tracked.add(i)
            else:
                tracked.discard(i)
            if old >= kth or value >= kth:
                dirty = True

        if len(tracked) < self.k:
            return self._rank(range(len(scores)))
        if not dirty and len(tracked) <= self.limit:
            return self.answer
        return self._rank(sorted(tracked))


def special(initial, k):
    """Build an independent online board. Each call supplies one complete batch."""
    return _Board(initial, k)
