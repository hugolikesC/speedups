"""A rolling list of the most requested documents in a catalog archive."""

from random import Random


_NAME = "Popular documents in a catalog archive"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Each collection has 128 consecutive document IDs. A featured guide
    # sends readers to a cluster of related documents within one collection.
    def interval(guide, traffic, share):
        counts = {}
        sessions = 3 * traffic // 4 + pick(traffic // 2 + 1)
        for _ in range(sessions):
            length = (1, 1, 1, 2, 2, 3, 4, 6, 8, 10)[pick(10)]
            if pick(100) < share:
                start = guide + pick(8)
            else:
                start = 128 * pick(32) + pick(129 - length)
            for doc in range(start, start + length):
                points = 5 if pick(5) == 0 else 1
                counts[doc] = counts.get(doc, 0) + points
        return counts

    # Start with four quarters of an hour already in the rolling window.
    featured = pick(32)
    guide = 128 * featured + pick(112)
    window = [interval(guide, 8, 20) for _ in range(4)]
    scores = [0] * 4096
    for counts in window:
        for doc, points in counts.items():
            scores[doc] += points
    initial = tuple(scores)
    batches = [()]

    # Six two-hour periods, from quiet browsing to launch traffic and back.
    periods = ((8, 20), (64, 75), (24, 25), (80, 70), (40, 55), (12, 15))
    for phase, (traffic, share) in enumerate(periods):
        if phase:
            featured = (featured + 1 + pick(31)) % 32
            guide = 128 * featured + pick(112)
        if phase in (2, 4):
            batches.append(())  # Reopening the list before the next rollup.
        for _ in range(8):
            incoming = interval(guide, traffic, share)
            expired = window.pop(0)
            window.append(incoming)
            changes = []
            for doc in sorted(incoming.keys() | expired.keys()):
                delta = incoming.get(doc, 0) - expired.get(doc, 0)
                if delta:
                    scores[doc] += delta
                    changes.append((doc, scores[doc]))
            batches.append(tuple(changes))
    return {_NAME: (initial, 32, tuple(batches))}


class _Shelf:
    """Track a reserve of contenders behind the visible list."""

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.reserve = min(2 * k, len(initial))
        self._rebuild()

    def _retain(self, order):
        # Freeze the threshold pair even if this document later changes score.
        prefix = order[:self.reserve]
        self.members = set(prefix)
        self.boundary = prefix[-1]
        self.floor = self.scores[self.boundary]

    def _rebuild(self):
        scores = self.scores
        n = len(scores)
        if self.reserve < n:
            # Most catalog items are idle. Positive scores can fill both pages
            # without considering zero or negative scores when enough exist.
            order = [doc for doc, value in enumerate(scores) if value > 0]
            if len(order) < self.reserve:
                order = list(range(n))
            order.sort(key=scores.__getitem__, reverse=True)
            self._retain(order)
        else:
            order = sorted(range(n), key=scores.__getitem__, reverse=True)
        self.answer = tuple(order[:self.k])
        return self.answer

    def apply(self, batch):
        if not batch:
            return self.answer
        scores = self.scores
        if self.reserve == len(scores) or 2 * len(batch) >= len(scores):
            for doc, value in batch:
                scores[doc] = value
            return self._rebuild()

        members = self.members
        floor, boundary = self.floor, self.boundary
        visible_floor = scores[self.answer[-1]]
        dirty = False
        for doc, value in batch:
            previous = scores[doc]
            if value == previous:
                continue
            scores[doc] = value
            if previous < floor and value < floor:
                continue
            if value > floor or (value == floor and doc <= boundary):
                members.add(doc)
            else:
                members.discard(doc)
            if previous >= visible_floor or value >= visible_floor:
                dirty = True

        if len(members) < self.k:
            return self._rebuild()
        trim = len(members) > 2 * self.reserve
        if not dirty and not trim:
            return self.answer

        # Restore ID order first, then exploit the stability of list.sort.
        order = sorted(members)
        order.sort(key=scores.__getitem__, reverse=True)
        if trim:
            self._retain(order)
        self.answer = tuple(order[:self.k])
        return self.answer


def special(initial, k):
    return _Shelf(initial, k)
