"""Maintain the leading club IDs in a cycling cup as results are revised."""

from bisect import bisect_left, insort_left
from heapq import nlargest
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Eight completed rounds. Each round awards zero through twenty points.
    initial = tuple(sum(pick(21) for _ in range(8)) for _ in range(2400))
    waiting = list(range(len(initial)))
    published = []
    batches = [()]  # Opening display before any new results arrive.
    for _ in range(47):
        changes = []
        for _ in range(pick(6)):
            pool = published if published and draw() < 0.15 else waiting
            club = pool.pop(pick(len(pool)))
            # Replace the ninth-round award, including on a later correction.
            changes.append((club, initial[club] + pick(21)))
        published.extend(club for club, _ in changes)
        batches.append(tuple(changes))
    return {"Cycling cup club standings during a scoring round":
            (initial, 20, tuple(batches))}


def _leaders(scores, limit):
    ids = range(len(scores))
    if limit * 4 >= len(scores):
        return sorted(ids, key=scores.__getitem__, reverse=True)[:limit]

    # A normal cup total fits in one byte. The index of a byte is the club ID.
    # Wide or negative totals use a stable heap selection.
    try:
        find = bytes(scores).find
    except (ValueError, OverflowError):
        return nlargest(limit, ids, key=scores.__getitem__)

    order = []
    for points in range(255, -1, -1):
        club = find(points)
        while club >= 0:
            order.append(club)
            if len(order) == limit:
                return order
            club = find(points, club + 1)
    return order


class _Standings:
    __slots__ = ("scores", "k", "limit", "shift_budget", "front", "reply")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.limit = min(len(initial), k + (k + 3) // 4)
        self.shift_budget = len(initial) * len(initial).bit_length()
        self._select()

    def _select(self):
        scores = self.scores
        order = _leaders(scores, self.limit)
        self.front = [(-scores[i], i) for i in order]
        self.reply = tuple(order[:self.k])
        return self.reply

    def apply(self, batch):
        if not batch:
            return self.reply

        scores = self.scores
        front = self.front
        count = len(batch)
        # Bound list shifts for large replacement batches or deep standings.
        if count * (len(front) + count) > self.shift_budget:
            for club, value in batch:
                scores[club] = value
            return self._select()

        # Keep both thresholds fixed until all replacements have been applied.
        last = front[-1]
        floor = -last[0]
        visible = front[self.k - 1]
        full = len(front) == len(scores)
        changed = False
        for club, value in batch:
            old = scores[club]
            if old == value:
                continue
            scores[club] = value
            if old < floor and value < floor:
                continue
            before = (-old, club)
            after = (-value, club)
            if before <= last:
                front.pop(bisect_left(front, before))
            if full or after <= last:
                insort_left(front, after)
            if before <= visible or after <= visible:
                changed = True

        # Every untracked club ranks strictly behind the old last key.
        if len(front) < self.k:
            return self._select()
        if len(front) > self.limit:
            del front[self.limit:]
        if changed:
            self.reply = tuple(club for _, club in front[:self.k])
        return self.reply


def special(initial, k):
    return _Standings(initial, k)
