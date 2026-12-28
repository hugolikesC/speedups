"""Rank upcoming departures by recent requests for live travel information."""

from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    lines = 72 + pick(25)
    runs = 33 + pick(9)
    first_hub = pick(lines)
    trunk = tuple((first_hub + j * (lines // 4)) % lines for j in range(4))
    timetable = []
    for line in range(lines):
        headway = 15 + pick(10)
        first = pick(headway)
        for run in range(runs):
            due = first + run * headway + pick(3)
            timetable.append((due, line in trunk))

    n = len(timetable)
    scores = [-1] * n
    counts = [[0] * n for _ in range(5)]

    def advance(minute):
        expired = counts[minute % 5]
        changes = []
        for i, (due, busy) in enumerate(timetable):
            remaining = due - minute
            old = scores[i]
            if 0 < remaining <= 30:
                if busy:
                    views = 2 + pick(7) + int(remaining <= 8) * 3
                else:
                    views = int(pick(10) < 2)
                    if remaining <= 8:
                        views += int(pick(3) == 0)
                new = max(old, 0) + views - expired[i]
                expired[i] = views
            elif old >= 0:
                new = -1
            else:
                continue
            if old != new:
                scores[i] = new
                changes.append((i, new))
        return tuple(changes)

    now = 150 + pick(70)
    for minute in range(now - 4, now + 1):
        advance(minute)
    initial = tuple(scores)
    k = 8 + pick(7)
    batches = [()]  # A display request before the next minute closes.
    for _ in range(39 + pick(17)):
        if pick(7) == 0:
            batches.append(())
        else:
            now += 1
            batches.append(advance(now))
    return {'Most viewed upcoming transit departures': (initial, k, tuple(batches))}


class _Board:
    """Keep the short list of current departures separate from the timetable."""

    def __init__(self, initial, k):
        n = len(initial)
        self.k = k
        self.scores = list(initial)
        self.active = {i: i - n * score for i, score in enumerate(initial) if score >= 0}
        self.last = None

    def apply(self, batch):
        if not batch and self.last is not None:
            return self.last

        active, scores, k = self.active, self.scores, self.k
        n = len(scores)
        for i, score in batch:
            scores[i] = score
            if score >= 0:
                active[i] = i - n * score
            else:
                active.pop(i, None)

        if len(active) >= k:
            # Smaller keys come first. The remainder is always the stable ID.
            leaders = sorted(active.values())[:k]
            self.last = tuple(key % n for key in leaders)
        else:
            # Negative scores can differ. Preserve their order too.
            self.last = tuple(sorted(range(n), key=scores.__getitem__, reverse=True)[:k])
        return self.last


def special(initial, k):
    return _Board(initial, k)
