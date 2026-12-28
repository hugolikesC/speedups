"""A live cutoff board for a multi-venue archery qualifier."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(limit * draw())

    def end_score(level):
        return sum(min(10, level + pick(5) - 2) for _ in range(3))

    # Each venue has 48 entries and reports either live or by score sheet.
    venues = 20 + pick(9)
    live = tuple(draw() < 0.4 for _ in range(venues))
    levels = tuple(6 + pick(5) for _ in range(48 * venues))
    totals = [sum(end_score(level) for _ in range(4)) for level in levels]
    initial = tuple(totals)
    batches = []
    for _ in range(6):
        windows = [[] for _ in range(7)]
        points = [end_score(level) for level in levels]
        for venue in range(venues):
            sheet = 2 + pick(3)
            for i in range(48 * venue, 48 * (venue + 1)):
                # Live submissions cluster in the middle of each scoring period.
                window = int((draw() + draw() + draw()) * 7 / 3) if live[venue] else sheet
                totals[i] += points[i]
                windows[window].append((i, totals[i]))
        batches.extend(tuple(window) for window in windows)

        # A few ring values are revised after review. Publish absolute totals.
        edits = []
        for _ in range(1 + pick(4)):
            i = pick(len(totals))
            if i not in edits:
                edits.append(i)
                totals[i] += -1 if points[i] == 30 or pick(2) else 1
        batches.append(tuple((i, totals[i]) for i in edits))
        batches.append(())  # Refresh the board while waiting for the next end.

    return {"Archery qualification standings across venues": (initial, 32, tuple(batches))}


class _Board:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.top = None

    def _rank_all(self):
        scores = self.scores
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        self.top = tuple(order[:self.k])
        return self.top

    def apply(self, batch):
        scores, k, top = self.scores, self.k, self.top
        if not batch and top is not None:
            return top
        if top is None or 2 * k >= len(scores):
            for i, value in batch:
                scores[i] = value
            return self._rank_all()

        last = top[-1]
        cutoff = scores[last]
        changed = False
        entrants = []
        for i, value in batch:
            old = scores[i]
            if value == old:
                continue
            scores[i] = value
            if old > cutoff or (old == cutoff and i <= last):
                changed = True
            elif value > cutoff or (value == cutoff and i < last):
                entrants.append(i)
        if not changed and not entrants:
            return top

        # Sort IDs first so the stable descending score sort breaks ties by ID.
        entrants.extend(top)
        entrants.sort()
        entrants.sort(key=scores.__getitem__, reverse=True)
        tail = entrants[k - 1]
        # Omitted entries are strictly behind the OLD cutoff, including ties.
        if scores[tail] < cutoff or (scores[tail] == cutoff and tail > last):
            return self._rank_all()
        self.top = tuple(entrants[:k])
        return self.top


def special(initial, k):
    return _Board(initial, k)
