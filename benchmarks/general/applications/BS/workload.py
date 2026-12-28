"""Display the highest scores from each entry's latest six-arrow end."""

from random import Random


_MAX_END = 60


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    venues, entries = 24, 64
    levels = tuple(5 + pick(5) for _ in range(venues * entries))

    def shoot(i):
        total = 0
        level = levels[i]
        for _ in range(6):
            if pick(100):  # A miss scores zero.
                total += min(10, level + pick(4) - pick(4))
        return total

    initial = tuple(shoot(i) for i in range(len(levels)))
    batches = [()]  # Open the board before any new scores arrive.
    for _ in range(5):
        order = list(range(venues))
        for j in range(venues - 1, 0, -1):
            other = pick(j + 1)
            order[j], order[other] = order[other], order[j]
        for start in range(0, venues, 4):
            batches.append(tuple((i, shoot(i))
                                 for venue in order[start:start + 4]
                                 for i in range(venue * entries, (venue + 1) * entries)))

    # During the final three ends, results are released simultaneously.
    batches.append(())
    for _ in range(3):
        batches.append(tuple((i, shoot(i)) for i in range(len(levels))))
    return {"Latest archery end standings": (initial, 24, tuple(batches))}


def _leaders(scores, k):
    find = scores.find
    result = []
    for points in range(_MAX_END, -1, -1):
        i = find(points)
        while i != -1:
            result.append(i)
            if len(result) == k:
                return tuple(result)
            i = find(points, i + 1)
    raise ValueError("Requested more entries than the board contains")


class _Board:
    def __init__(self, initial, k):
        self.k = k
        self.last = None
        if min(initial) >= 0 and max(initial) <= _MAX_END:
            self.scores = bytearray(initial)
        else:
            self.scores = list(initial)

    def apply(self, batch):
        if not batch and self.last is not None:
            return self.last
        scores = self.scores
        for i, points in batch:
            if (points > _MAX_END or points < 0) and isinstance(scores, bytearray):
                # Preserve all earlier writes, including those in this batch.
                self.scores = scores = list(scores)
            scores[i] = points
        if isinstance(scores, bytearray):
            self.last = _leaders(scores, self.k)
        else:
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            self.last = tuple(order[:self.k])
        return self.last


def special(initial, k):
    return _Board(initial, k)
